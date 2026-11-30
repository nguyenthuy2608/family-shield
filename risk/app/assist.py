"""Guardian assistant (spec §7b, addendum-all §C/D): brief (why risky, scenario card, call script) + read-only chat."""
from app import explain, llm
from app.agents import tools
from app.agents.runtime import DISCLAIMER, AgentSpec, run, validate
from app.pii import pii_scrub

PROMPT_VERSION = "guardian.brief.v1"
REFUSAL = "Mình chỉ hỗ trợ về cảnh báo giao dịch này. Bạn muốn biết vì sao giao dịch rủi ro, hay nên hỏi gì khi gọi kiểm tra?"
SKILLS = {
    "why_risky": "Giải thích vì sao rủi ro bằng reason_codes trong alert và kịch bản giống nhất (gọi get_scenario_guide nếu có).",
    "how_to_verify": "Gợi ý cách gọi kiểm tra: gọi get_call_script, nêu 3 câu hỏi; khuyên gọi trực tiếp bằng số quen thuộc.",
    "what_if": "Nếu có counterfactuals trong alert thì nêu; không thì nói chưa có thông tin đó.",
    "how_it_works": "Trả lời về cách Family Shield hoạt động bằng search_faq; trích id faq.",
}
INTENT_TO_SKILL = {"next_step": "how_to_verify", "contacts": "how_to_verify", "inform_family": "how_to_verify"}


def _who(ctx: dict) -> str:
    return ctx["data"].get("relation") or "người thân của bạn"


def _scenario_sentence(ctx: dict) -> tuple[str, str | None]:
    ls = ctx["data"].get("likely_scenario") or {}
    g = tools.get_scenario_guide(ctx, ls.get("code"))
    if not g:
        return "", None
    return f"Mẫu này có nhiều dấu hiệu giống chiêu {g['data']['name'].lower()}.", g["id"]


def _why_template(ctx: dict) -> tuple[str, list[str]]:
    codes = ctx["data"].get("reason_codes") or []
    src = (ctx["data"].get("blacklist_source") or {}).get("source")
    text = explain.template(codes, "guardian", src).replace("Người thân của bạn", _who(ctx).capitalize()) if codes else ""
    sentence, sid = _scenario_sentence(ctx)
    return " ".join(x for x in (text, sentence) if x), ["alert"] + ([sid] if sid else [])


def fallback(skill: str, ctx: dict, observations: list[dict], p) -> tuple[str, list[str], list[str]]:
    who = _who(ctx)
    if skill == "urgent_safety":
        return (f"Bạn hãy bình tĩnh. Gọi ngay cho {who} bằng số quen thuộc. Nếu có dấu hiệu bị đe doạ, "
                "hãy báo công an nơi gần nhất.", ["alert"], [f"Gọi trực tiếp cho {who}", "Báo công an nơi gần nhất"])
    if skill == "escalate_human":
        return (f"Bản demo chưa có tổng đài viên; khi triển khai thật sẽ chuyển bạn tới nhân viên hỗ trợ. Trước mắt, "
                f"bạn hãy gọi trực tiếp cho {who} bằng số quen thuộc.", ["alert"], [f"Gọi trực tiếp cho {who}"])
    if skill == "why_risky":
        text, cited = _why_template(ctx)
        return text or "Giao dịch có dấu hiệu rủi ro theo hệ thống chấm điểm.", cited, [f"Gọi cho {who}"]
    if skill == "how_to_verify":
        s = tools.get_call_script(ctx)
        qs = " ".join(f"({i}) {q}" for i, q in enumerate(s["data"]["questions"], 1))
        return f"Bạn gọi cho {who} bằng số quen thuộc và hỏi: {qs}", ["call_script"], [f"Gọi cho {who}"]
    if skill == "how_it_works":
        hits = tools.search_faq(ctx, p.normalized)
        if hits:
            return hits[0]["data"]["a"], [hits[0]["id"]], []
    if skill == "what_if":
        cf = ctx["data"].get("counterfactuals")
        if cf:
            return " ".join(cf[:2]), ["alert"], []
        return "Hiện mình chưa có thông tin để so sánh trường hợp đó.", ["alert"], []
    if skill == "clarify":
        return f"Bạn muốn hỏi vì sao giao dịch rủi ro, hay nên hỏi gì khi gọi cho {who}?", ["alert"], []
    return REFUSAL, ["alert"], []


def _escalate(ctx: dict, p) -> bool:
    return p.distress or (ctx["data"].get("likely_scenario") or {}).get("code") == "X1"


PREFETCH = {
    "why_risky": lambda ctx, p: [tools.get_scenario_guide(ctx, (ctx["data"].get("likely_scenario") or {}).get("code"))],
    "how_to_verify": lambda ctx, p: [tools.get_call_script(ctx)],
    "how_it_works": lambda ctx, p: tools.search_faq(ctx, p.normalized),
    "what_if": lambda ctx, p: [{"id": "counterfactuals", "data": ctx["data"]["counterfactuals"]}
                               if ctx["data"].get("counterfactuals") else None],
}

SPEC = AgentSpec(
    name="guardian", skills=SKILLS, intent_to_skill=INTENT_TO_SKILL, fallback=fallback, escalate=_escalate,
    prefetch=PREFETCH,
    tools={"get_scenario_guide": lambda ctx, code=None: tools.get_scenario_guide(ctx, code),
           "get_call_script": lambda ctx, **_: tools.get_call_script(ctx),
           "search_faq": lambda ctx, query="", **_: tools.search_faq(ctx, query),
           "get_counterfactuals": lambda ctx, **_: ({"id": "counterfactuals", "data": ctx["data"]["counterfactuals"]}
                                                    if ctx["data"].get("counterfactuals") else None),
           "get_blacklist_source": lambda ctx, **_: ({"id": "blacklist", "data": ctx["data"]["blacklist_source"]}
                                                     if ctx["data"].get("blacklist_source") else None)})


def chat(ctx: dict, sig: str, question: str, history: list[dict] | None = None, client=None) -> dict:
    return run(SPEC, ctx, sig, question, history, client=client)


BRIEF_SYSTEM = (
    "Viết lại đoạn 'why' cho người thân bằng tiếng Việt đơn giản, bình tĩnh, 2-3 câu dưới 20 từ. CHỈ dùng ý trong "
    "'why' và 'relation'; không thêm số liệu, tên, số điện thoại; không nói chắc chắn lừa đảo, dùng 'có nhiều dấu hiệu "
    "giống'. Trả JSON {\"why\": \"...\"}."
)


def brief(ctx: dict, sig: str, client=None) -> dict:
    """Parts 1–3 of the verification screen; cached by (codes, scenario, relation) through the LLM cache."""
    from app.agents import context
    context.verify(ctx, sig, SPEC.roles)
    why, cited = _why_template(ctx)
    guide = tools.get_scenario_guide(ctx, (ctx["data"].get("likely_scenario") or {}).get("code"))
    script = tools.get_call_script(ctx)
    obs = [tools.get_alert(ctx), script] + ([guide] if guide else [])
    mode = "template"
    payload = {"why": why, "relation": pii_scrub(_who(ctx)), "codes": ctx["data"].get("reason_codes"),
               "scenario": guide["data"]["code"] if guide else None}
    try:
        out, _ = llm.complete_json("assist", PROMPT_VERSION, BRIEF_SYSTEM, payload, max_tokens=150, client=client)
        cand = str(out.get("why", "")).strip()
        if cand and not validate(cand, cited, obs, ctx):
            why, mode = cand, "live"
    except llm.LLMUnavailable as e:
        mode = e.mode
    card = None
    if guide:
        d = guide["data"]
        card = {"code": d["code"], "name": d["name"], "signs": d["signs"], "advice": d["advice"], "sources": d["sources"]}
    what_if = (ctx["data"].get("counterfactuals") or [])[:2]  # Task 19
    return {"why": why, "scenario_card": card, "call_script": script["data"]["questions"], "what_if": what_if, "cited": cited,
            "llm_mode": mode, "disclaimer": DISCLAIMER,
            "chat_enabled": llm.enabled() and mode != "cap_reached"}  # spec §7b: no LLM -> hide chat
