from fastapi.testclient import TestClient

from app import scorer
from app.main import app

client = TestClient(app)

SCENE1 = {
    "at": "2026-12-01T21:30:00+07:00", "amount": 48_500_000, "balance": 50_000_000, "user_median_amount": 800_000,
    "is_new_recipient": True, "recipient_account_age_days": 3, "recipient_unique_senders_24h": 8,
    "on_call": True, "pasted_account": True,
}


def test_scene1_rules_critical(monkeypatch):
    monkeypatch.setattr(scorer, "_model", None)
    r = client.post("/score", json=SCENE1)
    assert r.status_code == 200
    body = r.json()
    assert body["level"] == "CRITICAL"
    assert "MULE_PATTERN" in body["reason_codes"]
    assert body["likely_scenario"]["code"] == "A1"
    assert body["engine"] == "rules"


def test_normal_low(monkeypatch):
    monkeypatch.setattr(scorer, "_model", None)
    r = client.post("/score", json={"at": "2026-12-01T10:00:00+07:00", "amount": 300_000, "balance": 10_000_000,
                                    "user_median_amount": 400_000})
    body = r.json()
    assert body["level"] == "LOW"
    assert body["reason_codes"] == []


def test_invalid_payload_422():
    assert client.post("/score", json={"amount": -5}).status_code == 422
