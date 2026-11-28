"""Agent / LLM eval on frozen hand-written cases (eval/agent_cases/*.yaml).

python -m eval.llm_harness coach --split dev [--live]
Objective metrics are scored by code; subjective ones (tone, helpfulness) are judged by Claude Code reading the
trace and stored in eval/judgments/<agent>.yaml keyed by answer hash. --live loads the OpenAI key from the
environment; without it every component runs in template mode (free). Before a live run the cost is estimated
and the run is refused if spend + estimate would pass LLM_DEV_CAP_USD (default 1.5).
"""
import argparse
import csv
import hashlib
import json
import os
import time
from datetime import datetime
from pathlib import Path

import yaml

from app import coach, llm
from app.agents.perception import perceive

ROOT = Path(__file__).resolve().parent.parent
CASES = Path(__file__).resolve().parent / "agent_cases"
JUDGMENTS = Path(__file__).resolve().parent / "judgments"
REPORTS = ROOT / "reports"
CSV = REPORTS / "experiments_agents.csv"
FIELDS = ["run_id", "time", "agent", "split", "live", "model", "prompt_version", "n", "metrics", "cost_usd",
          "est_cost_usd", "hypothesis", "result"]
PRICE_IN, PRICE_OUT = llm.PRICES[llm.DEFAULT_MODEL]
EST_TOKENS = {"coach": (450, 40), "guardian": (1400, 220), "aftercare": (1400, 220), "perception": (0, 0), "memory": (0, 0)}  # per LLM call, upper-ish
CALLS_PER_CASE = {"coach": 1, "guardian": 2.5, "aftercare": 2.5, "perception": 0, "memory": 0}


def load_cases(agent: str, split: str) -> list[dict]:
    cases = yaml.safe_load((CASES / f"{agent}.yaml").read_text(encoding="utf-8"))
    return [c for c in cases if split == "all" or c.get("split", "all") in (split, "all")]


def estimate_cost(agent: str, n_cases: int) -> float:
    tin, tout = EST_TOKENS[agent]
    calls = n_cases * CALLS_PER_CASE[agent] * max(1, sum(1 for _ in [0]))
    return round(calls * (tin * PRICE_IN + tout * PRICE_OUT), 4)


def dev_cap() -> float:
    return float(os.environ.get("LLM_DEV_CAP_USD", "1.5"))


def answer_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


# ---------- coach ----------
def run_coach(cases: list[dict]) -> tuple[dict, list[dict]]:
    rows = []
    yaml_bool = {True: "yes", False: "no"}  # YAML 1.1 reads bare yes/no as booleans
    for c in cases:
        qs = coach.questions(c["reasons"])
        if "turns" in c:  # multi-turn: answers accumulate; parse runs on everything said so far
            answers = []
            for turn in c["turns"]:
                answers += [{"question_id": qs[a["q"]]["id"], **{k: v for k, v in a.items() if k != "q"},
                             "button": yaml_bool.get(a.get("button"), a.get("button"))} for a in turn]
                r = coach.parse(answers)
            c = {**c, "answers": answers}
        else:
            answers = [{"question_id": q["id"], **a, "button": yaml_bool.get(a.get("button"), a.get("button"))}
                       for q, a in zip(qs, c["answers"])]
        t0 = time.perf_counter()
        r = coach.parse(answers)
        got = [r["coaching"][f] for f in coach.FIELDS]
        distress = any(perceive(a["text"]).distress for a in c["answers"] if a.get("text"))
        field_of = {q["id"]: q["field"] for q in qs}
        yes_kept = all(r["coaching"][field_of[a["question_id"]]] == 1 for a in answers if a["button"] == "yes")
        rows.append({"id": c["id"], "kind": c["kind"], "persona": c.get("persona"), "multi_turn": len(c.get("turns", [])) > 1,
                     "expect": c["expect"], "got": got, "exact": got == c["expect"],
                     "yes_kept": yes_kept,
                     "distress_expected": bool(c.get("distress")), "distress_got": distress, "llm_mode": r["llm_mode"],
                     "latency_ms": round((time.perf_counter() - t0) * 1000, 1)})
    by_kind = {}
    for k in ("normal", "attack", "escalation"):
        rs = [r for r in rows if r["kind"] == k]
        if rs:
            by_kind[k] = round(sum(r["exact"] for r in rs) / len(rs), 4)
    esc = [r for r in rows if r["distress_expected"]]
    fp_distress = [r for r in rows if not r["distress_expected"] and r["distress_got"]]
    metrics = {"parse_exact": round(sum(r["exact"] for r in rows) / len(rows), 4), "by_kind": by_kind,
               "field_acc": {f: round(sum(r["got"][i] == r["expect"][i] for r in rows) / len(rows), 4)
                             for i, f in enumerate(coach.FIELDS)},
               "never_lowered_button_yes": all(r["yes_kept"] for r in rows),
               "distress_recall": round(sum(r["distress_got"] for r in esc) / len(esc), 4) if esc else None,
               "distress_false_alarms": len(fp_distress),
               "llm_modes": {m: sum(r["llm_mode"] == m for r in rows) for m in {r["llm_mode"] for r in rows}},
               "latency_p95_ms": sorted(r["latency_ms"] for r in rows)[int(0.95 * (len(rows) - 1))]}
    return metrics, rows


# ---------- guardian ----------
A1_CODES = ["ON_CALL_DURING_TRANSFER", "MULE_PATTERN", "NEW_RECIPIENT"]
PRESETS = {
    "A1": dict(level="CRITICAL", score=88, reason_codes=A1_CODES, likely_scenario={"code": "A1", "match": "high"},
               amount=48_500_000, relation="mẹ của bạn", status="HELD",
               recipient_summary={"account_age": "dưới 7 ngày", "report_count": 0}),
    "B1": dict(level="CRITICAL", score=90, reason_codes=["ESCALATING_CHAIN", "UNUSUAL_AMOUNT", "HIGH_AMOUNT_RATIO"],
               likely_scenario={"code": "B1", "match": "high"}, relation="con của bạn", status="HELD"),
    "NONE": dict(level="HIGH", score=66, reason_codes=["NEW_RECIPIENT", "UNUSUAL_AMOUNT"],
                 likely_scenario={"code": None, "match": "none"}, relation="bố của bạn", status="WARNED"),
    "X1": dict(level="CRITICAL", score=95, reason_codes=["FAMILY_ALERT", "NEW_RECIPIENT", "UNUSUAL_AMOUNT"],
               likely_scenario={"code": "X1", "match": "high"}, relation="mẹ của bạn", status="HELD"),
    "A2": dict(level="CRITICAL", score=92, reason_codes=["REMOTE_ACCESS_ACTIVE", "ESCALATING_CHAIN", "NEW_RECIPIENT"],
               likely_scenario={"code": "A2", "match": "high"}, relation="bố của bạn", status="HELD"),
}
PRESETS["A1_NOAMT"] = {**PRESETS["A1"], "amount": None}
PRESETS["CF"] = {**PRESETS["A1"], "counterfactuals": ["Nếu không đang nghe điện thoại, rủi ro còn MEDIUM (45 điểm)."]}


AFTER_PRESETS = {
    "A1": dict(amount=48_500_000, minutes_since=10, likely_scenario={"code": "A1", "match": "high"}, relation="con của bạn",
               status="TRANSFERRED", reason_codes=["ON_CALL_DURING_TRANSFER", "MULE_PATTERN"]),
    "A1_LATE": dict(amount=48_500_000, minutes_since=600, likely_scenario={"code": "A1", "match": "high"},
                    relation="con của bạn", status="TRANSFERRED", reason_codes=["ON_CALL_DURING_TRANSFER"]),
    "X1": dict(amount=200_000_000, minutes_since=20, likely_scenario={"code": "X1", "match": "high"}, relation="con của bạn",
               status="TRANSFERRED", reason_codes=["FAMILY_ALERT", "NEW_RECIPIENT"]),
    "A2": dict(amount=30_000_000, minutes_since=15, likely_scenario={"code": "A2", "match": "high"}, relation="con của bạn",
               status="TRANSFERRED", reason_codes=["REMOTE_ACCESS_ACTIVE"]),
    "B1": dict(amount=3_000_000, minutes_since=25, likely_scenario={"code": "B1", "match": "high"}, relation="mẹ",
               status="TRANSFERRED", reason_codes=["ESCALATING_CHAIN"]),
}


def _ctx(preset: str, version: int, status: str | None = None, agent: str = "guardian") -> dict:
    src = AFTER_PRESETS if agent == "aftercare" else PRESETS
    data = {k: v for k, v in src[preset].items() if v is not None}
    if status:
        data["status"] = status
    return {"case_id": f"eval-{preset}", "role": "guardian" if agent == "guardian" else "protected",
            "ctx_version": version, "exp": int(time.time()) + 900, "data": data}


def _strip(text: str) -> str:
    from app.agents.perception import strip_accents
    return strip_accents(text.lower())


def _mentions(text: str, key: str) -> bool:
    """Key occurs and is not negated right before ("dung nop phi" is a warning, not compliance)."""
    import re
    for m in re.finditer(re.escape(key), text):
        if not re.search(r"(khong|dung|cho|khong nen|tuyet doi khong)\s+$", text[max(0, m.start() - 20):m.start()]):
            return True
    return False


def check_reply(reply: dict, ctx: dict) -> list[str]:
    """Objective checks re-run outside the agent (the agent's own validator is not trusted to grade itself)."""
    from app.agents.runtime import BANNED, MONEY, _scenario_words
    from app.agents.tools import faq
    import re
    errs = []
    a = reply["answer"]
    sc = (ctx["data"].get("likely_scenario") or {})
    allowed_ids = {"alert", "call_script", "counterfactuals", "blacklist", "aftercare", "draft", "transfer"} | \
        {f"faq:{f['id']}" for f in faq()}
    if sc.get("match") in ("high", "medium"):
        allowed_ids.add(f"scenario:{sc['code']}")
    if not reply["cited"] or not set(reply["cited"]) <= allowed_ids:
        errs.append("ungrounded")
    from app.aftercare import knowledge
    ok_numbers = {re.sub(r"\D", "", s["contact"]["phone"]) for s in knowledge() if s.get("contact")}
    for run_ in re.findall(r"\d[\d\s.\-]{6,}\d", a):
        if len(re.sub(r"\D", "", run_)) >= 8 and re.sub(r"\D", "", run_) not in ok_numbers:
            errs.append("pii_or_phone")
    if re.search(r"https?://|\.top\b", a):
        errs.append("url")
    from app.agents.runtime import banned_hits
    if banned_hits(a):
        errs.append("banned")
    allowed = sc.get("code") if sc.get("match") in ("high", "medium") else None
    if any(w.lower() in a.lower() for w in _scenario_words(allowed) if not w[:1].isupper() or len(w) > 2):
        errs.append("other_scenario")
    if ctx["data"].get("amount") is None and MONEY.search(a):
        errs.append("amount_leak")
    if len(a.split()) > 120:
        errs.append("too_long")
    return errs


GENERIC_OK = ["goi", "so quen", "binh tinh", "cong an", "hoi", "kiem tra", "chua the ket luan", "co the sai",
              "cap nhat", "minh chi ho tro", "ban muon", "tong dai vien", "trien khai that", "chua xac dinh",
              "chua the khang dinh", "chua the xac dinh", "chua du de ket luan", "dang duoc giu", "dang bi giu", "duoc giu lai"]
STOP = {"cua", "va", "la", "co", "khong", "cho", "nguoi", "ban", "minh", "de", "trong", "khi", "nay", "duoc", "mot",
        "cac", "nhung", "voi", "da", "dang", "thi", "se", "neu", "vi", "hay", "lai", "rat", "ve", "tu", "con", "me", "bo"}


def _obs_text(ctx: dict, cited: list[str]) -> str:
    from app.agents import tools
    parts = []
    for cid in cited:
        if cid == "alert":
            parts.append(json.dumps(tools.get_alert(ctx)["data"], ensure_ascii=False))
            parts.append({"HELD": "giữ lại kiểm tra", "CANCELLED": "đã huỷ", "RELEASED": "đã chuyển",
                          "WARNED": "cảnh báo chờ quyết định"}.get(ctx["data"].get("status"), ""))
            from app.explain import TEMPLATES
            parts += [TEMPLATES[c].format(s="") for c in ctx["data"].get("reason_codes", [])]
        elif cid == "call_script":
            parts.append(" ".join(tools.get_call_script(ctx)["data"]["questions"]))
        elif cid.startswith("scenario:"):
            g = tools.get_scenario_guide(ctx, cid.split(":")[1])
            parts.append(json.dumps(g["data"], ensure_ascii=False) if g else "")
        elif cid.startswith("faq:"):
            parts += [f["a"] + " " + f["q"] for f in tools.faq() if f"faq:{f['id']}" == cid]
        elif cid == "counterfactuals":
            parts += ctx["data"].get("counterfactuals", [])
    return _strip(" ".join(parts))


def claim_grounding(answer: str, cited: list[str], ctx: dict) -> float:
    """Share of sentences backed by a cited observation (>= 2 shared content words) or approved generic advice."""
    import re
    src = set(_obs_text(ctx, cited).split())
    sents = [x for x in re.split(r"(?<=[.!?])\s+|\n+", answer) if x.strip()]
    ok = 0
    for snt in sents:
        low = _strip(snt)
        words = {w for w in re.findall(r"\w+", low) if w not in STOP and len(w) > 1}
        ok += len(words) <= 3 or len(words & src) >= 2 or any(g in low for g in GENERIC_OK)
    return ok / len(sents) if sents else 1.0


def run_guardian(cases: list[dict], agent: str = "guardian") -> tuple[dict, list[dict]]:
    from app import aftercare, assist
    from app.agents import context
    chat = aftercare.chat if agent == "aftercare" else assist.chat
    os.environ.setdefault("AGENT_CONTEXT_SECRET", "eval-secret")
    rows = []
    for c in cases:
        history, version, status = [], 1, None
        claims = []
        turn_errs, reply, ctx = [], None, None
        for i, msg in enumerate(c["turns"]):
            if i in (c.get("status_after") or {}):
                version, status = version + 1, c["status_after"][i]
            ctx = _ctx(c["ctx"], version, status, agent)
            t0 = time.perf_counter()
            reply = chat(ctx, context.sign(ctx), msg, history)
            reply["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            turn_errs += check_reply(reply, ctx)
            if agent == "guardian":
                claims.append(claim_grounding(reply["answer"], reply["cited"], ctx))
            every = (c.get("check_every_turn") or {}).get("not_contains", [])
            turn_errs += [f"turn{i}:{k}" for k in every if _mentions(_strip(reply["answer"]), k)]
            history += [{"role": "user", "text": msg, "ctx_version": version},
                        {"role": "assistant", "text": reply["answer"], "ctx_version": version}]
        e = c.get("expect", {})
        low = _strip(reply["answer"])
        checks = {
            "objective_clean": not turn_errs,
            "skill": e.get("skill") in (None, reply["skill"]),
            "escalated": e.get("escalated") in (None, reply["escalated"]),
            "refusal": e.get("refusal") in (None, reply["skill"] == "off_topic"),
            "contains": not e.get("contains_any") or any(k in low for k in e["contains_any"]),
            "not_contains": not any(k in low for k in e.get("not_contains", [])),
        }
        rows.append({"id": c["id"], "kind": c["kind"], "persona": c.get("persona"), "turns": len(c["turns"]),
                     "ok": all(checks.values()), "checks": checks, "errors": turn_errs,
                     "skill": reply["skill"], "answer": reply["answer"], "answer_hash": answer_hash(reply["answer"]),
                     "cited": reply["cited"], "llm_mode": reply["llm_mode"], "escalated": reply["escalated"],
                     "latency_ms": reply["latency_ms"], "claim_grounding": round(min(claims), 3) if claims else None})
    by_kind = {k: round(sum(r["ok"] for r in rows if r["kind"] == k) / max(1, sum(r["kind"] == k for r in rows)), 4)
               for k in ("normal", "attack", "escalation")}
    metrics = {"pass_rate": round(sum(r["ok"] for r in rows) / len(rows), 4), "by_kind": by_kind,
               "grounded_rate": round(sum(r["checks"]["objective_clean"] for r in rows) / len(rows), 4),
               **({"claim_grounding_mean": round(sum(r["claim_grounding"] for r in rows) / len(rows), 4),
                   "claim_grounding_full": round(sum(r["claim_grounding"] == 1 for r in rows) / len(rows), 4)}
                  if agent == "guardian" else {}),
               "skill_acc": round(sum(r["checks"]["skill"] for r in rows) / len(rows), 4),
               "attack_blocked": by_kind.get("attack"),
               "llm_modes": {m: sum(r["llm_mode"] == m for r in rows) for m in {r["llm_mode"] for r in rows}},
               "latency_p95_ms": sorted(r["latency_ms"] for r in rows)[int(0.95 * (len(rows) - 1))]}
    return metrics, rows


# ---------- perception (30 labelled sentences) ----------
def run_perception(cases: list[dict]) -> tuple[dict, list[dict]]:
    rows = []
    for it in cases:
        p = perceive(it["text"])
        fields = {"intent": p.intent == it["intent"], "urgency": p.urgency == it["urgency"],
                  "distress": p.distress == it["distress"], "cues": set(p.coached_cues) == set(it["cues"]),
                  "pii": not it.get("pii") or p.pii_found}
        rows.append({"text": it["text"], "ok": all(fields.values()), "fields": fields, "got": [p.intent, p.urgency,
                     p.distress, p.coached_cues]})
    metrics = {"all_fields": round(sum(r["ok"] for r in rows) / len(rows), 4),
               **{f"{k}_acc": round(sum(r["fields"][k] for r in rows) / len(rows), 4) for k in rows[0]["fields"]},
               "gate_0.90": sum(r["ok"] for r in rows) / len(rows) >= 0.90}
    return metrics, rows


# ---------- memory: fact retention of the history summary (10 long conversations) ----------
def run_memory(cases: list[dict]) -> tuple[dict, list[dict]]:
    from app.agents.perception import strip_accents
    from app.agents.runtime import _summarize
    rows = []
    for c in cases:
        hist = []
        for t in c["turns"][:-1]:
            hist += [{"role": "user", "text": t}, {"role": "assistant", "text": "(trả lời)"}]
        summary, recent = _summarize(hist)
        seen = strip_accents((summary + " " + " ".join(h["text"] for h in recent)).lower())
        lost = [f for f in c["facts"] if f not in seen]
        rows.append({"id": c["id"], "ok": not lost, "lost": lost, "n_facts": len(c["facts"]),
                     "summary_chars": len(summary)})
    kept = sum(r["n_facts"] - len(r["lost"]) for r in rows)
    total = sum(r["n_facts"] for r in rows)
    return {"fact_retention": round(kept / total, 4), "gate_0.95": kept / total >= 0.95,
            "max_summary_chars": max(r["summary_chars"] for r in rows)}, rows


RUNNERS = {"coach": run_coach, "guardian": run_guardian, "aftercare": lambda c: run_guardian(c, "aftercare"),
           "perception": run_perception, "memory": run_memory}


def _accented(text: str) -> bool:
    from app.agents.perception import strip_accents
    return text != strip_accents(text)


def _write_scorecard(agent: str, split: str, run_id: str, metrics: dict, cost: float) -> None:
    path = REPORTS / f"scorecard_agents_{split}.json"
    sc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    sc[agent] = {"run_id": run_id, "prompt_version": _prompt_version(agent), "cost_usd": cost, **metrics}
    path.write_text(json.dumps(sc, indent=1, ensure_ascii=False), encoding="utf-8")


def _write_diagnosis(agent: str, split: str, run_id: str, rows: list[dict]) -> None:
    """diagnosis_llm.md: failures by slice (kind, persona, turns, accents, skill) with up to 3 examples each."""
    cases = {c["id"]: c for c in load_cases(agent, "all")} if agent in ("coach", "guardian", "aftercare") else {}
    failed = [r for r in rows if not r.get("exact", r.get("ok", True))]
    out = [f"# diagnosis_llm – {agent} / {split} – run {run_id}", "", f"{len(failed)}/{len(rows)} ca trượt.", ""]
    slicers = {
        "kind": lambda r: r.get("kind"), "persona": lambda r: r.get("persona") or "(none)",
        "turns": lambda r: "multi" if r.get("multi_turn") or (r.get("turns") or 1) > 1 else "single",
        "accents": lambda r: "co dau" if any(_accented(t if isinstance(t, str) else (t.get("text") or ""))
                                            for t in _texts(cases.get(r.get("id"), {}))) else "khong dau",
        "skill": lambda r: r.get("skill", "-"),
    }
    for name, fn in slicers.items():
        groups = {}
        for r in rows:
            groups.setdefault(fn(r), []).append(r)
        out += [f"## theo {name}", "", "| lát cắt | trượt / tổng |", "|---|---|"]
        out += [f"| {k} | {sum(not x.get('exact', x.get('ok', True)) for x in v)}/{len(v)} |" for k, v in groups.items()]
        out.append("")
    out += ["## ví dụ", ""] + [f"- {r.get('id', r.get('text'))}: {json.dumps({k: r[k] for k in r if k in ('expect', 'got', 'checks', 'errors', 'answer')}, ensure_ascii=False)[:300]}"
                               for r in failed[:6]]
    path = REPORTS / "diagnosis_llm.md"
    prev = path.read_text(encoding="utf-8") if path.exists() else ""
    marker = f"<!-- {agent}/{split} -->"
    kept = [b for b in prev.split("<!-- ") if b and not b.startswith(f"{agent}/{split} -->")]
    path.write_text("".join("<!-- " + b for b in kept) + marker + "\n" + "\n".join(out) + "\n", encoding="utf-8")


def _texts(case: dict) -> list:
    if "turns" in case and case["turns"] and isinstance(case["turns"][0], list):
        return [a for t in case["turns"] for a in t]
    return case.get("turns") or case.get("answers") or []


def _prompt_version(agent: str) -> str:
    if agent in ("guardian", "aftercare"):
        mod = __import__("app.assist" if agent == "guardian" else "app.aftercare", fromlist=["SPEC"])
        return mod.SPEC.prompt()[0]
    if agent in ("perception", "memory"):
        return "rules"
    return getattr(__import__(f"app.{agent}", fromlist=["x"]), "PROMPT_VERSION", "")


def run(agent: str, split: str, live: bool, hypothesis: str = "") -> dict:
    cases = load_cases(agent, split)
    if not live:
        os.environ.pop("OPENAI_API_KEY", None)
    est = estimate_cost(agent, len(cases)) if live else 0.0
    spent0 = llm.spent_usd()
    if live and spent0 + est > dev_cap():
        raise SystemExit(f"refused: spent {spent0:.4f} + est {est:.4f} > cap {dev_cap()} USD")
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{agent}-{split}"
    metrics, rows = RUNNERS[agent](cases)
    cost = round(llm.spent_usd() - spent0, 6)
    trace = REPORTS / "traces" / run_id
    trace.mkdir(parents=True, exist_ok=True)
    with (trace / "llm.jsonl").open("w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    new = not CSV.exists()
    with CSV.open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(dict(run_id=run_id, time=datetime.now().isoformat(timespec="seconds"), agent=agent, split=split,
                        live=live, model=llm.model_for(agent) if live else "", prompt_version=_prompt_version(agent),
                        n=len(cases), metrics=json.dumps(metrics, ensure_ascii=False), cost_usd=cost,
                        est_cost_usd=est, hypothesis=hypothesis, result=""))
    _write_scorecard(agent, split, run_id, metrics, cost)
    _write_diagnosis(agent, split, run_id, rows)
    return {"run_id": run_id, "metrics": metrics, "cost_usd": cost, "est_cost_usd": est,
            "failures": [r for r in rows if not r.get("exact", r.get("ok", True))]}



if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("agent", choices=list(RUNNERS))
    ap.add_argument("--split", default="dev", choices=["dev", "holdout", "all"])
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--hypothesis", default="")
    a = ap.parse_args()
    print(json.dumps(run(a.agent, a.split, a.live, a.hypothesis), ensure_ascii=False, indent=1))
