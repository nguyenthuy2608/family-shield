"""Task 17: assistant after money has been sent — ordered action plan + read-only chat (shared agent runtime)."""
from functools import lru_cache
from pathlib import Path

import yaml

from app.agents import context, tools
from app.agents.runtime import DISCLAIMER, AgentSpec, run
from app.pii import pii_scrub, round_amount

KNOWLEDGE = Path(__file__).resolve().parent.parent / "data" / "aftercare.yaml"
PROMPT_VERSION = "aftercare.v2"
GOLDEN_MINUTES = 30
ROLES = ("protected", "guardian")  # contract: the sender, or a protector helping them
ESCALATE_AMOUNT = 50_000_000
REFUSAL = "Mình chỉ hỗ trợ việc cần làm sau giao dịch này. Bạn muốn biết bước tiếp theo hay số liên hệ chính thức?"


@lru_cache(maxsize=1)
def knowledge() -> list[dict]:
    return yaml.safe_load(KNOWLEDGE.read_text(encoding="utf-8"))


def _scenario(ctx: dict) -> str | None:
    ls = ctx["data"].get("likely_scenario") or {}
    return ls.get("code") if ls.get("match") in ("high", "medium") else None


def ordered_steps(ctx: dict) -> list[dict]:
    by_id = {s["id"]: s for s in knowledge()}
    scen = _scenario(ctx)
    specific = sorted((s for s in knowledge() if scen in s.get("scenarios", [])), key=lambda s: s["order_hint"])
    urgent = (ctx["data"].get("minutes_since") or 0) < GOLDEN_MINUTES
    core = ["contact_wallet", "contact_bank", "evidence"] if urgent else ["evidence", "contact_wallet", "contact_bank"]
    ids = [s["id"] for s in specific] + core + ["police", "inform_family", "second_scam"]
    out = []
    for i, sid in enumerate(ids, 1):
        s = by_id[sid]
        step = {"order": i, "id": sid, "action": s["action"], "why": s["why"], "deadline_hint": s["deadline_hint"],
                "source_url": s.get("source_url", "internal")}
        if s.get("contact") and s.get("verified"):
            step["contact"] = s["contact"]
        out.append(step)
    return out


def _escalate(ctx: dict, p=None) -> bool:
    return bool((p and p.distress) or _scenario(ctx) == "X1" or (ctx["data"].get("amount") or 0) >= ESCALATE_AMOUNT)


def plan(ctx: dict, sig: str) -> dict:
    context.verify(ctx, sig, ROLES)
    return {"steps": ordered_steps(ctx), "share_with_guardians": _escalate(ctx), "escalated": _escalate(ctx),
            "llm_mode": "template", "disclaimer": DISCLAIMER}


def _steps_obs(ctx: dict, **_) -> dict:
    return {"id": "aftercare", "data": {"steps": ordered_steps(ctx)}}


def _draft(ctx: dict, **_) -> dict:
    who = pii_scrub(ctx["data"].get("relation") or "người thân")  # observation -> reaches the LLM
    return {"id": "draft", "data": {"text": f"{who.capitalize()} ơi, mình vừa chuyển tiền cho người lạ và nghi bị lừa. "
                                            "Mình đang báo ví và công an, gọi lại cho mình nhé.", "send": "user_only"}}


def _transfer(ctx: dict, **_) -> dict:
    d = ctx["data"]
    out = {k: d[k] for k in ("amount", "minutes_since", "status", "likely_scenario") if d.get(k) is not None}
    if "amount" in out:
        out["amount"] = round_amount(out["amount"])  # spec §10: rounded before the LLM
    return {"id": "transfer", "data": out}


def fallback(skill: str, ctx: dict, observations: list[dict], p) -> tuple[str, list[str], list[str]]:
    steps = ordered_steps(ctx)
    if skill == "urgent_safety":
        return ("Bạn hãy bình tĩnh. Nếu đang bị đe doạ, đến ngay cơ quan công an nơi gần nhất và gọi cho người thân.",
                ["aftercare"], ["Đến công an nơi gần nhất"])
    if skill == "contacts":
        lines = [f"{s['contact']['name']}: {s['contact']['phone']} ({s['contact'].get('note', '')})".replace(" ()", "")
                 for s in steps if s.get("contact")]
        return " ".join(lines) + ". Ngoài ra, trình báo công an nơi gần nhất.", ["aftercare"], ["Gọi tổng đài ví"]
    if skill == "second_scam_warning":
        s = next(x for x in steps if x["id"] == "second_scam")
        return f"{s['action']} {s['why']}", ["aftercare"], ["Không trả phí cho ai"]
    if skill == "inform_family":
        d = _draft(ctx)["data"]["text"]
        return f"Mình soạn sẵn tin nhắn, bạn xem rồi tự gửi: «{d}»", ["draft"], ["Tự gửi tin nhắn cho người thân"]
    if skill in ("next_step", "clarify"):
        s = steps[0]
        c = f" {s['contact']['name']}: {s['contact']['phone']}." if s.get("contact") else ""
        return f"Việc cần làm ngay: {s['action']}{c} ({s['deadline_hint']}.)", ["aftercare"], [s["action"][:60]]
    return REFUSAL, ["aftercare"], []


SPEC = AgentSpec(
    name="aftercare",
    skills={"next_step": "Nêu đúng bước có order = 1 trong get_aftercare_steps (thứ tự đã tính theo thời gian đã trôi), kèm thời hạn.",
            "contacts": "Nêu số liên hệ chính thức có trong get_aftercare_steps; không nêu số nào khác.",
            "second_scam_warning": "Cảnh báo lừa đảo lần 2 theo bước second_scam.",
            "inform_family": "Gọi draft_guardian_message, đưa bản nháp để người dùng tự gửi."},
    intent_to_skill={"how_to_verify": "next_step", "why_risky": "next_step", "what_if": "next_step",
                     "how_it_works": "next_step"},
    fallback=fallback, escalate=_escalate, roles=ROLES,
    prefetch={"next_step": lambda ctx, p: [_steps_obs(ctx)], "contacts": lambda ctx, p: [_steps_obs(ctx)],
              "second_scam_warning": lambda ctx, p: [_steps_obs(ctx)], "inform_family": lambda ctx, p: [_draft(ctx)],
              "urgent_safety": lambda ctx, p: [_steps_obs(ctx)], "off_topic": lambda ctx, p: [_steps_obs(ctx)],
              "clarify": lambda ctx, p: [_steps_obs(ctx)]},
    tools={"get_aftercare_steps": _steps_obs, "draft_guardian_message": _draft, "get_transfer": _transfer,
           "get_scenario_guide": lambda ctx, code=None: tools.get_scenario_guide(ctx, code),
           "search_faq": lambda ctx, query="", **_: tools.search_faq(ctx, query)})


def chat(ctx: dict, sig: str, question: str, history: list[dict] | None = None, client=None) -> dict:
    return run(SPEC, ctx, sig, question, history, client=client)
