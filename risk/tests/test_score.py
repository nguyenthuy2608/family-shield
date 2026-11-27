from app.rules import TxFeatures, score


def test_fake_police_is_high():
    f = TxFeatures(amount=50_000_000, balance=52_000_000, is_new_recipient=True, on_call=True)
    r = score(f)
    assert r["level"] == "HIGH"
    assert "ON_CALL_DURING_TRANSFER" in r["reason_codes"]


def test_normal_transfer_is_low():
    r = score(TxFeatures(amount=300_000, balance=10_000_000))
    assert r == {"score": 0, "level": "LOW", "reason_codes": []}
