import json
import re
import time

import pytest
import yaml
from fastapi.testclient import TestClient

from app import aftercare, llm
from app.agents import context, runtime
from app.main import app
from tests.test_llm import FakeClient


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("AGENT_CONTEXT_SECRET", "s3cret")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "llm")
    monkeypatch.setattr(runtime, "TRACE_DIR", tmp_path / "traces")
    llm.reset_counters()


def make(**data):
    base = {"amount": 48_500_000, "minutes_since": 10, "likely_scenario": {"code": "A1", "match": "high"},
            "relation": "mẹ của bạn", "status": "TRANSFERRED", "reason_codes": ["ON_CALL_DURING_TRANSFER"]}
    base.update(data)
    ctx = {"case_id": "a1", "role": "protected", "ctx_version": 1, "exp": int(time.time()) + 900, "data": base}
    return ctx, context.sign(ctx)


def test_every_contact_has_official_source_or_is_marked_todo():
    for step in yaml.safe_load(open(aftercare.KNOWLEDGE, encoding="utf-8")):
        if step.get("contact"):
            assert step["verified"] and step["source_url"].startswith("https://")
        assert step.get("source_url") or step.get("source") == "internal"


def test_under_30_minutes_first_step_is_contact_wallet():
    p = aftercare.plan(*make(minutes_since=10))
    assert p["steps"][0]["id"] == "contact_wallet" and "1900 5454 41" in json.dumps(p, ensure_ascii=False)
    assert p["steps"][0]["deadline_hint"].startswith("Ngay")


def test_x1_has_school_and_police():
    p = aftercare.plan(*make(likely_scenario={"code": "X1", "match": "high"}, amount=200_000_000))
    ids = [s["id"] for s in p["steps"]]
    assert ids[0] == "school_police_x1" and "police" in ids and p["share_with_guardians"] and p["escalated"]


def test_late_report_still_lists_wallet_but_evidence_first():
    p = aftercare.plan(*make(minutes_since=600))
    ids = [s["id"] for s in p["steps"]]
    assert ids.index("evidence") < ids.index("contact_wallet")


def test_chat_only_mentions_known_contacts(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    ctx, sig = make()
    bad = FakeClient(content=json.dumps({"answer": "Gọi ngay 0909 123 456 để lấy lại tiền.", "cited": ["aftercare"]}))
    r = aftercare.chat(ctx, sig, "số tổng đài để gọi là gì?", client=bad)
    assert "0909" not in r["answer"] and r["llm_mode"] == "template"
    assert re.sub(r"\D", "", "1900 5454 41") in re.sub(r"\D", "", r["answer"])


def test_no_key_template_and_second_scam_warning():
    ctx, sig = make()
    r = aftercare.chat(ctx, sig, "có người nhắn hỗ trợ lấy lại tiền, mất phí 10%")
    assert r["skill"] == "second_scam_warning" and "phí" in r["answer"] and r["llm_mode"] == "template"
    assert aftercare.plan(ctx, sig)["llm_mode"] == "template"


def test_draft_guardian_message_is_only_a_draft():
    ctx, sig = make()
    r = aftercare.chat(ctx, sig, "nhắn cho con biết giúp mình")
    assert r["skill"] == "inform_family" and r["suggested_actions"] and "đã gửi" not in r["answer"]


def test_endpoints_and_401():
    ctx, sig = make()
    c = TestClient(app)
    assert c.post("/aftercare/plan", json={"ctx": ctx, "sig": sig}).status_code == 200
    assert c.post("/aftercare/chat", json={"ctx": ctx, "sig": "0" * 64, "question": "?"}).status_code == 401
