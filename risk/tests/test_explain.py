import pytest
from fastapi.testclient import TestClient

from app import explain, llm
from app.main import app
from app.reasons import TRIGGERS
from tests.test_llm import FakeClient

CODES = list(TRIGGERS)


@pytest.fixture(autouse=True)
def no_key(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr(llm, "CACHE_DIR", tmp_path / "llm")
    monkeypatch.setattr(explain, "CACHE", {})
    llm.reset_counters()


def test_every_code_has_templates_that_pass_the_validator():
    for code in CODES:
        for audience in ("user", "guardian"):
            msg = explain.template(code and [code], audience)
            assert explain.validate(msg, [code]), (code, audience, msg)


@pytest.mark.parametrize("codes", [["ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO", "NEW_RECIPIENT"],
                                   ["MULE_PATTERN", "NEW_RECIPIENT_ACCOUNT"], ["ESCALATING_CHAIN"]])
def test_template_combinations_are_at_most_two_sentences(codes):
    msg = explain.template(codes, "guardian")
    assert explain.validate(msg, codes) and explain.sentence_count(msg) <= 2


def test_validator_rejects():
    codes = ["ON_CALL_DURING_TRANSFER"]
    assert not explain.validate("Bạn đang nghe điện thoại. Tài khoản nhận nhận tiền từ nhiều người lạ.", codes)
    assert not explain.validate("Giao dịch này an toàn, cứ chuyển đi.", codes)
    assert not explain.validate("Bạn đang nghe điện thoại. Câu hai. Câu ba.", codes)
    assert not explain.validate("Bạn đang nghe điện thoại, gọi 0912345678.", codes)
    assert not explain.validate("", codes)


def test_no_key_uses_template():
    r = explain.explain(["ON_CALL_DURING_TRANSFER"], "user")
    assert r["llm_mode"] == "template" and r["source"] == "template"
    assert r["message"] == explain.template(["ON_CALL_DURING_TRANSFER"], "user")


def test_cache_hit_does_not_call_llm(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    key = explain.cache_key(["NEW_RECIPIENT", "ON_CALL_DURING_TRANSFER"], "user")
    monkeypatch.setattr(explain, "CACHE", {key: "Bạn đang nghe điện thoại khi chuyển cho người nhận mới."})
    c = FakeClient()
    r = explain.explain(["ON_CALL_DURING_TRANSFER", "NEW_RECIPIENT"], "user", client=c)
    assert r["source"] == "cache" and r["llm_mode"] == "live" and c.calls == []


def test_llm_rewrite_used_when_valid_else_template(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    good = FakeClient(content='{"message": "Bạn đang nghe điện thoại trong lúc chuyển tiền, hãy dừng lại một chút."}')
    r = explain.explain(["ON_CALL_DURING_TRANSFER"], "user", client=good)
    assert r["source"] == "llm" and "điện thoại" in r["message"]
    bad = FakeClient(content='{"message": "Giao dịch an toàn, cứ chuyển."}')
    r = explain.explain(["NEW_DEVICE"], "user", client=bad)
    assert r["source"] == "template" and r["llm_mode"] == "template"


def test_payload_whitelist(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "k")
    c = FakeClient(content='{"message": "Đây là lần đầu bạn chuyển cho người nhận này."}')
    explain.explain(["NEW_RECIPIENT"], "user", client=c)
    import json
    payload = json.loads(c.calls[0]["messages"][-1]["content"])
    assert set(payload) == {"codes", "audience", "template"}


def test_explain_endpoint():
    client = TestClient(app)
    r = client.post("/explain", json={"reason_codes": ["MULE_PATTERN"], "audience": "guardian"})
    assert r.status_code == 200 and r.json()["llm_mode"] == "template"
    assert client.post("/explain", json={"reason_codes": ["NOT_A_CODE"]}).status_code == 422


def test_committed_cache_entries_all_pass_validator():
    cache = explain._load_cache()
    assert len(cache) >= 1000  # 575 code sets x 2 audiences, minus entries the LLM failed to phrase validly
    for key, msg in cache.items():
        audience, codes = key.split("|")
        assert audience in ("user", "guardian")
        assert explain.validate(msg, codes.split(",")), (key, msg)


def test_validator_rejects_age_honorifics():
    assert not explain.validate("Bác đang nghe điện thoại khi chuyển tiền.", ["ON_CALL_DURING_TRANSFER"])
    assert not explain.validate("Đây là lần đầu cô/chú chuyển cho người nhận này.", ["NEW_RECIPIENT"])
    assert explain.validate("Bạn đang nghe điện thoại khi chuyển tiền.", ["ON_CALL_DURING_TRANSFER"])
