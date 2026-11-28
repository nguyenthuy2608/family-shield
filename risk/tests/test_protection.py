from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app import protection, scorer
from app.main import app
from app.model import RiskModel


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load())
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)


def history(median: int, n: int = 60, days: int = 90) -> list[dict]:
    t0 = datetime(2026, 9, 1, 10)
    return [{"at": (t0 + timedelta(days=days * i / n, hours=i % 9)).isoformat(), "amount": int(median * (0.6 + (i % 5) * 0.2)),
             "balance": median * 20, "user_median_amount": median, "is_new_recipient": i % 7 == 0} for i in range(n)]


def test_base_rules_by_age():
    old = protection.suggest({"age_group": "45+", "role": "protected"}, {"median_amount": 500_000})
    assert old["auto_notify_level"] == "CRITICAL" and old["hold_minutes"] == 15
    young = protection.suggest({"age_group": "18-22", "role": "protected"}, {"median_amount": 200_000})
    assert young["chain_alert"] is True and young["reasons"]


def test_big_regular_sender_gets_higher_min_amount():
    big = protection.suggest({"age_group": "23-44"}, {"median_amount": 8_000_000}, history(8_000_000))
    small = protection.suggest({"age_group": "23-44"}, {"median_amount": 200_000}, history(200_000))
    assert big["notify_min_amount"] > small["notify_min_amount"]


def test_expected_false_alerts_at_most_one_per_month():
    for med in (200_000, 2_000_000, 8_000_000):
        s = protection.suggest({"age_group": "45+"}, {"median_amount": med}, history(med))
        assert s["expected_false_alerts_per_month"] <= 1


def test_endpoint():
    r = TestClient(app).post("/protection/suggest", json={"member": {"age_group": "45+", "role": "protected"},
                                                          "history_stats": {"median_amount": 600000},
                                                          "recent_history": history(600_000, n=20)})
    body = r.json()
    assert r.status_code == 200 and {"hold_minutes", "auto_notify_level", "notify_min_amount", "chain_alert", "reasons",
                                     "expected_false_alerts_per_month", "message", "llm_mode"} <= set(body)
