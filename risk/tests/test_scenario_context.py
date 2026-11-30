"""Scenario model sees victim context (age group, month) next to the risk features; the risk score does not."""
import math
from datetime import datetime

import pytest
from pydantic import ValidationError

from app.features import FEATURE_NAMES, SCENARIO_CONTEXT, scenario_context
from app.model import RiskModel
from app.schemas import ScoreRequest
from tests.test_model import model_dir  # noqa: F401  (module fixture: small trained model)


def test_scenario_context_values():
    assert scenario_context("18-22", datetime(2026, 9, 3, 10))[:2] == [0.0, 9.0]
    assert scenario_context("45+", datetime(2026, 1, 1))[:2] == [2.0, 1.0]
    age, month, _ = scenario_context(None, datetime(2026, 12, 1))
    assert math.isnan(age) and month == 12.0


def test_score_request_age_group_is_optional_and_checked():
    base = dict(at="2026-12-01T10:00:00", amount=1_000_000, balance=5_000_000)
    assert ScoreRequest(**base).user_age_group is None
    assert ScoreRequest(**base, user_age_group="18-22").user_age_group == "18-22"
    with pytest.raises(ValidationError):
        ScoreRequest(**base, user_age_group="60+")


def test_scenario_model_trained_with_context(model_dir):
    m = RiskModel.load(model_dir)
    assert m.booster.num_feature() == len(FEATURE_NAMES)  # risk model unchanged
    assert m.scenario_booster.num_feature() == len(FEATURE_NAMES) + len(SCENARIO_CONTEXT)
    f = {n: 0.0 for n in FEATURE_NAMES}
    f.update(on_call=1.0, amount_to_balance=0.95, is_new_recipient=1.0)
    assert m.likely(f, scenario_context("18-22", datetime(2026, 9, 1))).match in {"high", "medium", "none"}
    assert m.likely(f).match in {"high", "medium", "none"}  # unknown context -> NaN, still answers


def test_committed_scenario_model_has_context():
    m = RiskModel.load()
    assert m.scenario_booster is not None
    assert m.scenario_booster.num_feature() == len(FEATURE_NAMES) + len(SCENARIO_CONTEXT)
