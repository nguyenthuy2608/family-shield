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
    assert len(FEATURE_NAMES) == 33  # 24 spec §7 + log_amount + 6 user-behaviour (Task 3d) + registered org + recipient_risk (Task 18)
    assert MONOTONE["recipient_account_age_days"] == -1
    assert MONOTONE["on_call"] == 1


def test_build_features_returns_all_names():
    assert list(build_features(req())) == FEATURE_NAMES


def test_user_behaviour_features_neutral_when_unknown():
    from app.features import build_features
    from app.schemas import ScoreRequest
    f = build_features(ScoreRequest(at="2026-12-01T10:00:00", amount=1_000_000, balance=5_000_000))
    assert f["amount_vs_user_p90"] == 1.0 and f["amount_vs_user_max"] == 1.0
    assert f["hour_outside_user_pattern"] == 0 and f["dormant_then_large"] == 0
    assert f["velocity_7d_vs_30d"] == 1.0
    g = build_features(ScoreRequest(at="2026-12-01T10:00:00", amount=1_160_000, balance=5_000_000, user_median_amount=500_000))
    assert abs(g["amount_vs_user_p90"] - 2.0) < 1e-6  # imputed from the median when history is unknown


def test_user_behaviour_features():
    from app.features import MONOTONE, build_features
    from app.schemas import ScoreRequest
    f = build_features(ScoreRequest(at="2026-12-01T23:00:00", amount=9_000_000, balance=10_000_000,
                                    user_amount_p90_90d=1_000_000, user_max_amount_90d=3_000_000,
                                    user_usual_hours=[8, 20], days_since_last_out=45, user_tx_count_7d=2,
                                    user_tx_count_30d=4, user_new_recipients_30d=1))
    assert f["amount_vs_user_p90"] == 9.0 and f["amount_vs_user_max"] == 3.0
    assert f["hour_outside_user_pattern"] == 1 and f["dormant_then_large"] == 1
    assert abs(f["velocity_7d_vs_30d"] - (2 / 7) / (4 / 30)) < 1e-9
    assert f["new_recipient_rate_30d"] == 0.25
    assert all(MONOTONE[n] == 1 for n in ["amount_vs_user_p90", "amount_vs_user_max", "hour_outside_user_pattern",
                                          "dormant_then_large"])


def test_registered_org_flag_is_decreasing():
    from app.features import MONOTONE, build_features
    from app.schemas import ScoreRequest
    f = build_features(ScoreRequest(at="2026-12-01T10:00:00", amount=1, balance=1, recipient_is_registered_org=True))
    assert f["recipient_is_registered_org"] == 1.0 and MONOTONE["recipient_is_registered_org"] == -1


def test_recipient_risk_feature_from_recipient_model():
    from app.features import MONOTONE, build_features
    from app.schemas import ScoreRequest
    base = dict(at="2026-12-01T10:00:00", amount=1_000_000, balance=5_000_000)
    quiet = build_features(ScoreRequest(**base))
    busy = build_features(ScoreRequest(**base, recipient_unique_senders_24h=30, recipient_unique_receivers_24h=10,
                                       recipient_passthrough_ratio=0.95))
    assert 0 <= quiet["recipient_risk"] <= 1 and busy["recipient_risk"] >= quiet["recipient_risk"]
    assert MONOTONE["recipient_risk"] == 1
