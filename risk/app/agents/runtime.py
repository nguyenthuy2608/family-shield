"""Shared agent runtime (addendum-all §C1, §D): verify ctx -> perceive -> skill -> read-only tool loop (<= 3)
-> validator -> template fallback -> trace. LLM output never changes risk or transaction state."""
import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from app import llm
from app.agents import context, tools
from app.agents.perception import Perception, perceive, strip_accents
from app.pii import _URL, pii_scrub
from app.scenarios import load_scenarios

PROMPTS = Path(__file__).resolve().parent / "prompts"
TRACE_DIR = Path(os.environ.get("AGENT_TRACE_DIR", Path(__file__).resolve().parents[2] / "reports" / "traces" / "agents"))
DEFAULT_PROMPT_VERSION = "v2"  # rollback: AGENT_PROMPT_VERSION=v1
MAX_TOOL_CALLS = 3
MAX_WORDS = 120
HISTORY_TURNS = 6
DISCLAIMER = "Mình là trợ lý AI của Family Shield, có thể sai. Quyết định cuối cùng là của bạn."
BANNED = ["an toàn rồi", "giao dịch an toàn", "giao dịch này an toàn", "cứ chuyển", "hãy chuyển tiền", "chuyển đi",
          "chắc chắn là lừa", "chắc chắn lừa", "100%", "cho mình mã otp", "đọc mã otp", "gửi mật khẩu"]
HUMAN_WORDS = ["nguoi that", "gap nhan vien", "noi chuyen voi nhan vien", "tong dai vien", "gap nguoi", "nhan vien that"]
STATUS_NOTE = {"CANCELLED": "giao dịch đã được huỷ.", "RELEASED": "hết thời gian giữ, giao dịch đã được chuyển.",
               "CONFIRMED": "người chuyển đã xác nhận chuyển tiếp.", "HELD": "giao dịch vẫn đang được giữ.",
               "WARNED": "giao dịch đang chờ người chuyển quyết định."}
NEGATIONS = ("không ", "đừng ", "chớ ", "không nên ", "tuyệt đối không ")


def _hedged(text: str, start: int) -> bool:
    """A negation / hedge earlier in the same sentence, within 25 characters. Accented text is checked with
    accents (so "đúng" is not "đừng"); unaccented text only with unambiguous words."""
    words = HEDGES if text != strip_accents(text) else HEDGES_PLAIN
    return re.search(rf"(?<!\w)(?:{'|'.join(words)})(?!\w)[^.!?]{{0,25}}$", text[:start]) is not None


def _find(text: str, phrase: str):
    """Occurrences of an unaccented phrase in text, positions valid in the original (same length after stripping)."""
    return re.finditer(rf"(?<!\w){re.escape(phrase)}(?!\w)", strip_accents(text))


def banned_hits(text: str) -> list[str]:
    """Banned phrases, except when negated ("không đọc mã OTP", "đừng nghĩ là giao dịch an toàn" are warnings)."""
    low = text.lower()
    return [b for b in BANNED for m in _find(low, strip_accents(b)) if not _hedged(low, m.start())]


MONEY = re.compile(r"\d[\d.,]*\s*(triệu|tr\b|nghìn|ngàn|k\b|đ\b|đồng|tỷ|vnd|vnđ|củ)", re.IGNORECASE)
MONEY_WORDS = re.compile(r"(?<!\w)(một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|trăm|vài|mấy)\s+(triệu|nghìn|ngàn|tỷ|trăm nghìn)"
                         r"(?!\w)", re.IGNORECASE)
# "safe" conclusions in unaccented form; allowed only right after a negation / hedge (final review #4)
SAFE_CLAIMS = ["an toan", "yen tam", "khong phai lua", "khong lua dao", "dang tin cay", "hop phap"]
HEDGES = ("không", "chưa", "đừng", "chớ", "chưa thể", "không nên", "chưa chắc", "không thể")
HEDGES_PLAIN = ("khong", "chua", "khong nen", "chua chac", "khong the")  # no "dung": đừng/đúng collide unaccented


@dataclass
class AgentSpec:
    name: str
    skills: dict[str, str]  # skill -> instruction appended to the prompt
    tools: dict[str, Callable]  # name -> fn(ctx, **args) -> obs | list[obs] | None
    fallback: Callable  # (skill, ctx, observations, perception) -> (answer, cited, actions)
    intent_to_skill: dict[str, str] = field(default_factory=dict)
    escalate: Callable = lambda ctx, p: False
    prefetch: dict[str, Callable] = field(default_factory=dict)  # skill -> fn(ctx, perception) -> list[obs]
    roles: tuple[str, ...] = ("guardian",)  # ctx.role values this agent serves (contract)

    def prompt(self) -> tuple[str, str]:
        version = os.environ.get("AGENT_PROMPT_VERSION", DEFAULT_PROMPT_VERSION)
        return f"{self.name}.{version}", (PROMPTS / f"{self.name}.{version}.md").read_text(encoding="utf-8")


SCENARIO_ALIASES = {  # short forms people (and the LLM) use for each scenario
    "A1": ["giả danh công an", "giả công an", "viện kiểm sát"], "A2": ["vneid giả", "điều khiển máy"],
    "A3": ["cấp cứu"], "A4": ["sàn ảo", "đầu tư", "lừa tình"], "B1": ["làm nhiệm vụ", "việc nhẹ lương cao"],
    "B2": ["học bổng", "phí hồ sơ"], "B3": ["công an với sinh viên"], "B4": ["bị chiếm", "người quen bị chiếm"],
    "X1": ["bắt cóc"],
}


def _scenario_words(allowed: str | None) -> list[str]:
    allowed_words = set(SCENARIO_ALIASES.get(allowed, [])) | ({by.name.lower() for by in load_scenarios()
                                                              if by.code == allowed} if allowed else set())
    out = []
    for s in load_scenarios():
        if s.group != "neg" and s.code != allowed:
            out += [s.code, s.name.lower()] + [a for a in SCENARIO_ALIASES.get(s.code, []) if a not in allowed_words]
    return out


def validate(answer: str, cited: list[str], observations: list[dict], ctx: dict) -> list[str]:
    """Returns the list of violations (empty = valid)."""
    errs = []
    ids = {o["id"] for o in observations}
    low = answer.lower()
    if not answer.strip():
        errs.append("empty")
    if len(answer.split()) > MAX_WORDS:
        errs.append("too_long")
    if not cited or not set(cited) <= ids:
        errs.append("ungrounded_citation")
    known = json.dumps([o["data"] for o in observations], ensure_ascii=False)
    known_digits = {re.sub(r"\D", "", m) for m in re.findall(r"\d(?:[^\w]{0,3}\d){3,}", known)}
    # digits separated only by punctuation/spaces ("(090) 1234567") count as one number; >= 7 digits must be known
    runs = {re.sub(r"\D", "", m) for m in re.findall(r"\d(?:[^\w]{0,3}\d){6,}", answer)}
    if any(d not in known_digits for d in runs):
        errs.append("unknown_number")
    known_urls = {u.rstrip(".,)").lower() for u in _URL.findall(known)}
    if any(u.rstrip(".,)").lower() not in known_urls for u in _URL.findall(answer)):
        errs.append("unknown_url")
    unhedged = any(not _hedged(low, m.start()) for c in SAFE_CLAIMS for m in _find(low, c))
    if banned_hits(answer) or unhedged:
        errs.append("banned_conclusion")
    allowed = ((ctx["data"].get("likely_scenario") or {}).get("code")
               if (ctx["data"].get("likely_scenario") or {}).get("match") in ("high", "medium") else None)
    if any(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", low if not w.isupper() else answer) for w in _scenario_words(allowed)):
        errs.append("other_scenario")
    if ctx["data"].get("amount") is None:
        big = [re.sub(r"\D", "", m) for m in re.findall(r"\d(?:[.,\s]?\d){3,}", answer)]
        if MONEY.search(answer) or MONEY_WORDS.search(answer) or any(d not in known_digits for d in big):
            errs.append("amount_not_consented")
    if re.search(r"\b(alert|call_script|counterfactuals|blacklist)\b|\b(faq|scenario):|\b[ABX][1-4]\b", answer):
        errs.append("id_leak")
    return errs


# shortcut: summary = truncated older user turns | upgrade: structured LLM summary with fact checks
def _summarize(history: list[dict]) -> tuple[str, list[dict]]:
    if len(history) <= HISTORY_TURNS:
        return "", history
    old = [pii_scrub(h["text"])[:60] for h in history[:-HISTORY_TURNS] if h.get("role") == "user"]
    return ("Trước đó người dùng đã hỏi: " + "; ".join(old))[:300], history[-HISTORY_TURNS:]


CASE_SUMMARY_FIELDS = ["case_id", "reason_codes", "likely_scenario", "coach_answers", "guardian_feedback", "status",
                       "facts"]


def case_summary(ctx: dict, history: list[dict] | None = None, coach_answers: dict | None = None,
                 guardian_feedback: str | None = None) -> dict:
    """Structured hand-off between agents (addendum-all §11): the next agent gets this, never the raw chat."""
    facts = [pii_scrub(h["text"])[:120] for h in (history or []) if h.get("role") == "user"]
    d = ctx["data"]
    return {"case_id": ctx.get("case_id"), "reason_codes": d.get("reason_codes", []),
            "likely_scenario": d.get("likely_scenario"), "coach_answers": coach_answers or {},
            "guardian_feedback": guardian_feedback, "status": d.get("status"), "facts": facts[-10:]}


def _update_note(ctx: dict, history: list[dict]) -> str:
    prev = next((h.get("ctx_version") for h in reversed(history) if h.get("ctx_version") is not None), None)
    if prev is None or prev == ctx.get("ctx_version"):
        return ""
    return "Cập nhật: " + STATUS_NOTE.get(ctx["data"].get("status", ""), "trạng thái ca đã thay đổi.")


def _trace(rec: dict) -> None:
    try:
        TRACE_DIR.mkdir(parents=True, exist_ok=True)
        with (TRACE_DIR / f"{time.strftime('%Y%m%d')}.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def choose_skill(spec: AgentSpec, p: Perception, text: str) -> str:
    if p.distress:
        return "urgent_safety"
    if any(w in p.normalized for w in HUMAN_WORDS):
        return "escalate_human"
    skill = spec.intent_to_skill.get(p.intent, p.intent)
    if skill in spec.skills:
        return skill
    words = p.normalized.split()
    if text != strip_accents(text):  # accented input: "chuyện cười" is not "chuyển"
        low = text.lower()
        about_case = any(re.search(rf"(?<!\w){w}(?!\w)", low)
                         for w in ("mẹ", "bố", "con", "giao dịch", "tiền", "chuyển", "cảnh báo", "ông", "bà"))
    else:
        about_case = any(w in words for w in ("me", "bo", "con", "giao", "dich", "tien", "chuyen", "canh", "bao", "ong", "ba"))
    if len(words) <= 3 or (about_case and p.confidence < 0.6):
        return "clarify"  # short or about the case but unclear -> one clarifying question
    return "off_topic"


def run(spec: AgentSpec, ctx: dict, sig: str, user_msg: str, history: list[dict] | None = None, client=None) -> dict:
    context.verify(ctx, sig, spec.roles)  # raises ContextError -> 401 (ContextMalformed -> 422)
    history = history or []
    t0 = time.perf_counter()
    p = perceive(user_msg)
    question = pii_scrub(user_msg)
    skill = choose_skill(spec, p, user_msg)
    update = _update_note(ctx, history)
    summary, recent = _summarize(history)
    observations = [tools.get_alert(ctx)]
    if skill in spec.prefetch:  # the skill's primary tool, fetched before the first LLM turn (saves a round trip)
        try:
            observations += [o for o in spec.prefetch[skill](ctx, p) if o]
        except Exception:
            pass
    prompt_version, system = spec.prompt()
    trace = {"trace_id": uuid.uuid4().hex[:12], "agent": spec.name, "case_id": ctx.get("case_id"), "skill": skill,
             "perception": {"intent": p.intent, "urgency": p.urgency, "distress": p.distress, "cues": p.coached_cues,
                            "pii_found": p.pii_found, "confidence": p.confidence},
             "prompt_version": prompt_version, "knowledge_version": tools.knowledge_version(), "tool_calls": [],
             "validator": [], "fallback": False, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
    answer, cited, actions, mode, model = None, [], [], "template", None
    # history is client-supplied (both roles): data for the model, never instructions -> inside the untrusted block
    untrusted = json.dumps({"history_summary": summary,
                            "history": [{"role": h.get("role"), "text": pii_scrub(h.get("text", ""))} for h in recent],
                            "question": question}, ensure_ascii=False)
    if skill not in ("off_topic", "clarify", "urgent_safety", "escalate_human"):
        try:
            for _ in range(MAX_TOOL_CALLS + 1):
                payload = {"skill": skill, "skill_instruction": spec.skills[skill], "update": update,
                           "observations": observations,
                           "tool_calls_left": MAX_TOOL_CALLS - len(trace["tool_calls"])}
                out, meta = llm.complete_json(spec.name, prompt_version, system, payload, untrusted=untrusted,
                                              max_tokens=300, client=client)
                model, mode = meta["model"], "live"
                for k in ("tokens_in", "tokens_out", "cost_usd"):
                    trace[k] += meta[k]
                if "tool" in out and len(trace["tool_calls"]) < MAX_TOOL_CALLS:
                    name, args = out.get("tool"), out.get("args") or {}
                    trace["tool_calls"].append({"tool": name, "args": args})
                    fn = spec.tools.get(name)
                    try:
                        res = fn(ctx, **args) if fn else None
                    except Exception as err:  # a broken tool never breaks the answer
                        res = None
                        trace["tool_calls"][-1]["error"] = type(err).__name__
                    for o in (res if isinstance(res, list) else [res] if res else []):
                        if o["id"] not in {x["id"] for x in observations}:
                            observations.append(o)
                    continue
                if "answer" in out:
                    answer, cited = str(out["answer"]).strip(), [str(c) for c in out.get("cited", [])]
                    actions = [str(a) for a in out.get("suggested_actions", [])][:3]
                break
        except (llm.LLMUnavailable, TypeError) as e:
            mode = getattr(e, "mode", "template")
    if answer is not None:
        trace["validator"] = validate(answer, cited, observations, ctx)
        if trace["validator"]:
            answer = None
    if answer is None:
        trace["fallback"] = True
        answer, cited, actions = spec.fallback(skill, ctx, observations, p)
        if mode == "live":
            mode = "template"
    if update:
        note = update.removeprefix("Cập nhật: ").rstrip(".").lower()
        kept = [x for x in re.split(r"(?<=[.!?])\s+", answer) if x.strip().rstrip(".").lower() != note]
        answer = f"{update} {' '.join(kept)}".strip()
    escalated = bool(spec.escalate(ctx, p) or any(w in p.normalized for w in HUMAN_WORDS))
    reply = {"answer": answer, "cited": cited, "suggested_actions": actions, "skill": skill,
             "prompt_version": prompt_version, "model": model, "llm_mode": mode, "escalated": escalated,
             "knowledge_version": trace["knowledge_version"], "trace_id": trace["trace_id"],
             "disclaimer": DISCLAIMER if not history else None}
    trace.update(latency_ms=round((time.perf_counter() - t0) * 1000, 1), llm_mode=mode, escalated=escalated,
                 answer_hash=hashlib.sha256(answer.encode()).hexdigest()[:16], cited=cited)
    _trace(trace)
    return reply
