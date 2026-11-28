import pytest

from app.features import FEATURE_NAMES
from app.rules import level_of, rule_score


def feats(**kw):
    f = {n: 0.0 for n in FEATURE_NAMES}
    f.update(recipient_account_age_days=365.0, hour=12.0, chain_len=1.0, growth_ratio=1.0, monotonic_frac=1.0)
    f.update(kw)
    return f


@pytest.mark.parametrize(
    "value,expected",
    [(0, "LOW"), (29, "LOW"), (30, "MEDIUM"), (59, "MEDIUM"), (60, "HIGH"), (79, "HIGH"), (80, "CRITICAL"), (100, "CRITICAL")],
)
def test_level_boundaries(value, expected):
    assert level_of(value) == expected


def test_rule_score_normal_is_zero():
    score, contrib = rule_score(feats())
    assert score == 0
    assert all(v == 0 for v in contrib.values())


def test_rule_score_fake_police_is_critical():
    score, contrib = rule_score(feats(on_call=1.0, is_new_recipient=1.0, amount_to_balance=0.97))
    assert score >= 80
    assert contrib["on_call"] > 0


def test_rule_score_capped_at_100():
    score, _ = rule_score(feats(on_call=1, remote_access_app=1, is_new_recipient=1, amount_to_balance=1, new_device=1))
    assert score == 100
