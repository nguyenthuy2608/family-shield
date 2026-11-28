import math
from datetime import datetime, timedelta

from app.features import FEATURE_NAMES, MONOTONE, build_features
from app.schemas import RecentTx, ScoreRequest

AT = datetime(2026, 12, 1, 21, 30)


def req(**kw):
    base = dict(at=AT, amount=1_000_000, balance=10_000_000)
    base.update(kw)
    return ScoreRequest(**base)


def out(amount, minutes_ago):
    return RecentTx(amount=amount, at=AT - timedelta(minutes=minutes_ago), direction="out")


def test_chain_counts_only_out_within_24h():
    recent = [out(100_000, 60), out(200_000, 50), out(300_000, 40), out(400_000, 25 * 60),
              RecentTx(amount=50_000, at=AT - timedelta(minutes=70), direction="in")]
    f = build_features(req(recent_to_recipient=recent))
    assert f["chain_len"] == 4
    assert f["inbound_bait"] == 1


def test_growth_and_monotonic():
    recent = [out(500_000, 120), out(1_500_000, 60)]
    f = build_features(req(amount=4_000_000, recent_to_recipient=recent))
    assert f["growth_ratio"] == 8.0
    assert f["monotonic_frac"] == 1.0


def test_rapid_debits_10min():
    f = build_features(req(recent_to_recipient=[out(100_000, 3), out(100_000, 8), out(100_000, 30)]))
    assert f["rapid_debits"] == 3


def test_topup_then_out():
    assert build_features(req(amount=48_000_000, balance=50_000_000, topup_last_30m=50_000_000))["topup_then_out"] == 1
    assert build_features(req(amount=48_000_000, balance=50_000_000))["topup_then_out"] == 0


def test_zero_balance_safe():
    f = build_features(req(balance=0, amount=1_000_000))
    assert all(math.isfinite(v) for v in f.values())
    assert f["amount_to_balance"] == 1.0


def test_future_tx_ignored():
    future = RecentTx(amount=999_000, at=AT + timedelta(minutes=5), direction="out")
    assert build_features(req(recent_to_recipient=[future]))["chain_len"] == 1


def test_feature_names_match_monotone():
    assert set(MONOTONE) == set(FEATURE_NAMES)
    assert len(FEATURE_NAMES) == 25
    assert MONOTONE["recipient_account_age_days"] == -1
    assert MONOTONE["on_call"] == 1


def test_build_features_returns_all_names():
    assert list(build_features(req())) == FEATURE_NAMES
