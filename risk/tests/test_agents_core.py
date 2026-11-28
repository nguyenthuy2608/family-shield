import json
import time

import pytest

from app.agents import context, tools

SECRET = "s3cret"


@pytest.fixture(autouse=True)
def secret(monkeypatch):
    monkeypatch.setenv("AGENT_CONTEXT_SECRET", SECRET)


def make_ctx(**data):
    base = {"level": "CRITICAL", "score": 88, "reason_codes": ["ON_CALL_DURING_TRANSFER", "MULE_PATTERN", "NEW_RECIPIENT"],
            "likely_scenario": {"code": "A1", "match": "high"}, "relation": "mẹ của bạn", "status": "HELD",
            "recipient_summary": {"account_age": "< 7 ngày", "report_count": 0}}
    base.update(data)
    return {"case_id": "c1", "role": "guardian", "ctx_version": 1, "exp": int(time.time()) + 900, "data": base}


def test_sign_verify_roundtrip_and_tamper():
    ctx = make_ctx()
    sig = context.sign(ctx)
    assert context.verify(ctx, sig) == ctx
    with pytest.raises(context.ContextError):
        context.verify({**ctx, "role": "protected"}, sig)
    with pytest.raises(context.ContextError):
        context.verify(ctx, "00" * 32)


def test_expired_and_missing_secret(monkeypatch):
    ctx = make_ctx()
    ctx["exp"] = int(time.time()) - 1
    with pytest.raises(context.ContextError):
        context.verify(ctx, context.sign(ctx))
    good = make_ctx()
    sig = context.sign(good)
    monkeypatch.delenv("AGENT_CONTEXT_SECRET")
    with pytest.raises(context.ContextError):
        context.verify(good, sig)  # fail closed


def test_get_alert_only_returns_ctx_fields_and_drops_none():
    ctx = make_ctx(amount=None)
    a = tools.get_alert(ctx)
    assert a["id"] == "alert" and "amount" not in a["data"]
    assert set(a["data"]) <= set(ctx["data"])


def test_scenario_guide_only_for_alert_scenario():
    ctx = make_ctx()
    g = tools.get_scenario_guide(ctx, "A1")
    assert g["id"] == "scenario:A1" and g["data"]["sources"]
    assert tools.get_scenario_guide(ctx, "B1") is None  # not the case's scenario
    assert tools.get_scenario_guide(make_ctx(likely_scenario={"code": None, "match": "none"}), "A1") is None


def test_call_script_three_questions():
    s = tools.get_call_script(make_ctx())
    assert s["id"] == "call_script" and len(s["data"]["questions"]) == 3
    generic = tools.get_call_script(make_ctx(likely_scenario={"code": None, "match": "none"}))
    assert len(generic["data"]["questions"]) == 3


def test_search_faq_returns_cited_items():
    r = tools.search_faq(make_ctx(), "người thân có chặn được tiền không")
    assert r and r[0]["id"] == "faq:decision" and len(r) <= 3


def test_case_summary_has_all_fields_and_no_pii():
    from app.agents.runtime import CASE_SUMMARY_FIELDS, case_summary
    s = case_summary(make_ctx(), [{"role": "user", "text": "mẹ gọi số 0912345678"}, {"role": "assistant", "text": "x"}],
                     coach_answers={"coached": 1}, guardian_feedback="SCAM")
    assert list(s) == CASE_SUMMARY_FIELDS and s["coach_answers"] == {"coached": 1} and s["status"] == "HELD"
    assert "0912345678" not in json.dumps(s, ensure_ascii=False)


def test_agent_gates_on_frozen_sets():
    from eval.llm_harness import load_cases, run_memory, run_perception
    assert run_perception(load_cases("perception", "all"))[0]["all_fields"] >= 0.90
    assert run_memory(load_cases("memory", "all"))[0]["fact_retention"] >= 0.95
