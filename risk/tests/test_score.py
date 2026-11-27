import pytest

from app.rules import TxFeatures, level_of, score


def test_fake_police_is_critical():
    f = TxFeatures(amount=50_000_000, balance=52_000_000, is_new_recipient=True, on_call=True)
    r = score(f)
    assert r["level"] == "CRITICAL"
    assert "ON_CALL_DURING_TRANSFER" in r["reason_codes"]


def test_remote_access_to_new_recipient_is_high():
    r = score(TxFeatures(amount=2_000_000, balance=10_000_000, is_new_recipient=True, remote_access_app=True))
    assert r["level"] == "HIGH"


def test_normal_transfer_is_low():
    r = score(TxFeatures(amount=300_000, balance=10_000_000))
    assert r == {"score": 0, "level": "LOW", "reason_codes": []}


@pytest.mark.parametrize(
    "value,expected",
    [(0, "LOW"), (29, "LOW"), (30, "MEDIUM"), (59, "MEDIUM"), (60, "HIGH"), (79, "HIGH"), (80, "CRITICAL"), (100, "CRITICAL")],
)
def test_level_boundaries(value, expected):
    assert level_of(value) == expected
