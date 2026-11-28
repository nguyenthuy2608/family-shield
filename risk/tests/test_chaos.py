"""Chaos (addendum-agents-deep §2/§4): every failure mode answers with a fallback, never HTTP 500."""
import json
import time

import pytest
from fastapi.testclient import TestClient

from app import assist, features, llm, scorer
from app.agents import context, runtime
from app.main import app
from tests.test_agents_core import make_ctx
from tests.test_llm import FakeClient

client = TestClient(app, raise_server_exceptions=False)


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("AGENT_CONTEXT_SECRET", "s3cret")
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "llm")
    monkeypatch.setattr(runtime, "TRACE_DIR", tmp_path / "traces")
    llm.reset_counters()


def _signed(**kw):
    ctx = make_ctx(**kw)
    return {"ctx": ctx, "sig": context.sign(ctx)}


@pytest.mark.parametrize("failure", [FakeClient(exc=TimeoutError("4s")), FakeClient(content="{not json"),
                                     FakeClient(content='["list"]'), FakeClient(exc=ConnectionError("down"))])
def test_llm_failures_fall_back_everywhere(monkeypatch, failure):
    monkeypatch.setattr(llm, "_client", lambda: failure)
    assert client.post("/explain", json={"reason_codes": ["NEW_DEVICE"]}).json()["source"] in ("cache", "template")
    r = client.post("/coach/parse", json={"answers": [{"question_id": "on_call", "button": "yes", "text": "có"}]})
    assert r.status_code == 200 and r.json()["coaching"]["coached"] == 1
    r = client.post("/assist/chat", json={**_signed(), "question": "vì sao rủi ro?"})
    assert r.status_code == 200 and r.json()["llm_mode"] == "template" and r.json()["answer"]
    assert client.post("/assist/brief", json=_signed()).status_code == 200


def test_tool_error_falls_back(monkeypatch):
    def boom(ctx, **_):
        raise RuntimeError("tool down")
    monkeypatch.setitem(assist.SPEC.tools, "get_call_script", boom)
    monkeypatch.setattr(llm, "_client", lambda: FakeClient(script=['{"tool": "get_call_script", "args": {}}',
                                                                   json.dumps({"answer": "x", "cited": ["nope"]})]))
    r = client.post("/assist/chat", json={**_signed(), "question": "vì sao rủi ro?"})
    assert r.status_code == 200 and r.json()["answer"]


def test_expired_or_tampered_ctx_is_401_not_500():
    body = _signed()
    body["ctx"]["exp"] = int(time.time()) - 5
    assert client.post("/assist/chat", json={**body, "question": "?"}).status_code == 401
    body = _signed()
    body["ctx"]["data"]["amount"] = 1
    assert client.post("/assist/brief", json=body).status_code == 401


def test_budget_cap_reached_is_reported(monkeypatch):
    monkeypatch.setattr(llm, "daily_cap", lambda: 0)
    monkeypatch.setattr(llm, "_client", lambda: FakeClient())
    r = client.post("/assist/chat", json={**_signed(), "question": "vì sao rủi ro?"}).json()
    assert r["llm_mode"] == "cap_reached" and r["answer"]
    assert client.post("/assist/brief", json=_signed()).json()["chat_enabled"] is False


def test_broken_model_and_missing_recipient_model(monkeypatch, tmp_path):
    class Broken:
        version = "x"

        def predict(self, f):
            raise ValueError("corrupt")
    monkeypatch.setattr(scorer, "_model", Broken())
    monkeypatch.setattr(features, "RECIPIENT_MODEL", tmp_path / "missing.txt")
    features._recipient_booster.cache_clear()
    features.recipient_risk.cache_clear()
    r = client.post("/score", json={"at": "2026-12-01T10:00:00", "amount": 100000, "balance": 1000000})
    assert r.status_code == 200 and r.json()["engine"] == "rules"
    features._recipient_booster.cache_clear()
    features.recipient_risk.cache_clear()


def test_garbage_inputs_are_422_not_500():
    assert client.post("/score", json={"at": "not a date", "amount": 1, "balance": 1}).status_code == 422
    assert client.post("/assist/chat", json={"ctx": "x", "sig": 1}).status_code == 422
    assert client.post("/coach/parse", json={"answers": [{"question_id": "zzz", "button": "maybe"}]}).status_code == 422
