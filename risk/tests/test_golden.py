"""Golden tests on the committed model (spec §9, §12). Level mismatches are fixed in generator/calibration, never by demo rules."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st

from app import scorer
from app.model import MODEL_DIR, RiskModel
from app.scenarios import load_scenarios
from app.schemas import ScoreRequest
from data.generate import SCAM, _scam_session
from tests.conftest import FANIN

SCENES = json.loads((Path(__file__).resolve().parent.parent / "demo" / "scenes.json").read_text(encoding="utf-8"))
ORDER = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
# B4 (hijacked friend): spec signals are "new + urgent"; urgency is only known after the HIGH questions,
# so before them the textbook session has new recipient + unusual amount only (ledger Task 4).
GOLDEN_BAR = {"B4": 0.6, "B2": 0.75}  # B2: spec §8.2 "Tín hiệu yếu (ca khó)"


@pytest.fixture(autouse=True)
def committed_model(monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load(MODEL_DIR))


def _check(step):
    r = scorer.score_request(ScoreRequest(**step["request"]))
    exp = step["expect"]
    assert r.engine == "model"
    assert r.level in exp["levels"], (step["label"], r.score, r.level, r.reason_codes)
    for c in exp.get("codes_include", []):
        assert c in r.reason_codes, (step["label"], r.reason_codes)
    if "likely_scenario" in exp:
        assert r.likely_scenario.code == exp["likely_scenario"], (step["label"], r.likely_scenario)
    return r


@pytest.mark.parametrize("scene", ["scene1", "scene2"])
def test_demo_scene_levels(scene):
    levels = [ORDER.index(_check(step).level) for step in SCENES[scene]["steps"]]
    assert levels == sorted(levels), levels  # risk never drops as the chain grows


def test_scene2_answer_yes_raises_to_critical_answer_no_keeps_score():
    steps = SCENES["scene2"]["steps"]
    before = scorer.score_request(ScoreRequest(**steps[2]["request"]))
    no = dict(steps[2]["request"], coaching={"coached": 0, "secrecy_requested": 0, "urgency_pressure": 0})
    assert scorer.score_request(ScoreRequest(**no)).score == before.score
    assert scorer.score_request(ScoreRequest(**steps[3]["request"])).level == "CRITICAL"


requests = st.fixed_dictionaries({
    "at": st.datetimes(min_value=pd.Timestamp("2026-01-01").to_pydatetime(), max_value=pd.Timestamp("2026-12-31").to_pydatetime()),
    "amount": st.integers(10_000, 200_000_000), "balance": st.integers(0, 500_000_000),
    "user_median_amount": st.integers(0, 5_000_000), "is_new_recipient": st.booleans(),
    "recipient_account_age_days": st.integers(0, 3650), "recipient_unique_senders_24h": st.integers(0, 30),
    "on_call": st.booleans(), "pasted_account": st.booleans(), "topup_last_30m": st.integers(0, 50_000_000),
})


@settings(max_examples=200, deadline=None)
@given(req=requests, answers=st.tuples(*[st.integers(0, 1)] * 3))
def test_coaching_answers_never_lower_score(req, answers):
    """'Không' (0) is the default; any 'Có' (1) must not lower the score."""
    base = scorer.score_request(ScoreRequest(**req)).score
    coaching = dict(zip(["coached", "secrecy_requested", "urgency_pressure"], answers))
    assert scorer.score_request(ScoreRequest(**req, coaching=coaching)).score >= base


@pytest.mark.parametrize("code", SCAM)
def test_every_scam_scenario_textbook_session_at_least_high(code):
    """Golden = the textbook session: every expected signal on, scenario amounts and hours (spec §9).
    Recall on randomised sessions with missing signals is measured by eval.harness, not here."""
    params = {s.code: s.params for s in load_scenarios()}[code]
    textbook = dict(p_signals={k: 1.0 for k in params.get("p_signals", {})}, p_amount_overlap=0, p_hour_overlap=0)
    rng = np.random.default_rng(0)
    anchor = pd.Series(dict(date=pd.Timestamp("2026-09-10"), balance_before=20_000_000, user_median=500_000))
    caught = 0
    for i in range(20):
        rows = list(_scam_session(rng, code, params, anchor, "u", "45+", FANIN, f"g{i}", textbook))
        last = scorer.score_request(ScoreRequest(**rows[-1]["request"]))
        caught += ORDER.index(last.level) >= 2
    assert caught / 20 >= GOLDEN_BAR.get(code, 0.9), (code, caught)


def test_every_alert_at_medium_or_above_states_a_reason():
    for scene in ("scene1", "scene2"):
        for step in SCENES[scene]["steps"]:
            r = scorer.score_request(ScoreRequest(**step["request"]))
            if r.level != "LOW":
                assert r.reason_codes, (step["label"], r.score, r.level)
