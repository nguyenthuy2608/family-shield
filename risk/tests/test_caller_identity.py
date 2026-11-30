"""Coach 'Ai đang yêu cầu bạn chuyển khoản này?' -> caller_identity: feeds the scenario model only, never the score."""
import math
from datetime import datetime
from typing import get_args

import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import coach, scorer
from app.features import FEATURE_NAMES, SCENARIO_CONTEXT, build_features, scenario_context
from app.main import app
from app.model import RiskModel
from app.schemas import CallerIdentity, ScoreRequest

client = TestClient(app, raise_server_exceptions=False)
BASE = dict(at="2026-12-01T10:00:00", amount=9_000_000, balance=10_000_000, on_call=True, is_new_recipient=True)


def test_who_question_offers_every_identity():
    q = coach.WHO_QUESTION
    assert q["id"] == "who" and len(q["text"].split()) <= 15
    assert [o["id"] for o in q["options"]] == list(get_args(CallerIdentity))


def test_questions_endpoint_returns_who_question_next_to_yes_no_ones():
    r = client.post("/coach/questions", json={"reason_codes": ["ON_CALL_DURING_TRANSFER"]}).json()
    assert r["who_question"] == coach.WHO_QUESTION
    assert all(q["id"] != "who" for q in r["questions"])


def test_parse_reads_the_choice():
    r = coach.parse([{"question_id": "on_call", "button": "yes"}, {"question_id": "who", "choice": "authority"}])
    assert r["coaching"]["caller_identity"] == "authority" and r["coaching"]["coached"] == 1
    assert "caller_identity" not in coach.parse([{"question_id": "on_call", "button": "no"}])["coaching"]


def test_parse_endpoint_accepts_choice_and_rejects_unknown():
    ok = {"answers": [{"question_id": "who", "choice": "job_invest"}] + [{"question_id": q, "button": "no"}
                                                                         for q in list(coach.BANK)]}
    r = client.post("/coach/parse", json=ok)
    assert r.status_code == 200 and r.json()["coaching"]["caller_identity"] == "job_invest"
    bad = {"answers": [{"question_id": "who", "choice": "hacker"}]}
    assert client.post("/coach/parse", json=bad).status_code == 422


def test_coaching_caller_identity_is_optional_and_checked():
    assert ScoreRequest(**BASE).coaching.caller_identity is None
    assert ScoreRequest(**BASE, coaching={"caller_identity": "relative_news"}).coaching.caller_identity == "relative_news"
    with pytest.raises(ValidationError):
        ScoreRequest(**BASE, coaching={"caller_identity": "alien"})


def test_scenario_context_carries_identity():
    assert scenario_context("18-22", datetime(2026, 9, 3), "authority") == [0.0, 9.0, 1.0]
    assert scenario_context("45+", datetime(2026, 1, 1), "other") == [2.0, 1.0, 0.0]
    assert math.isnan(scenario_context("45+", datetime(2026, 1, 1))[2])
    assert SCENARIO_CONTEXT[-1] == "caller_identity"


@pytest.mark.parametrize("ident", list(get_args(CallerIdentity)))
def test_identity_never_changes_the_risk_score(ident, monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load())
    plain = ScoreRequest(**BASE, coaching={"coached": 1})
    told = ScoreRequest(**BASE, coaching={"coached": 1, "caller_identity": ident})
    assert build_features(plain) == build_features(told)
    a = scorer.score_request(plain, with_counterfactuals=False)
    b = scorer.score_request(told, with_counterfactuals=False)
    assert (a.score, a.level, a.reason_codes) == (b.score, b.level, b.reason_codes)


def test_committed_scenario_model_reads_identity():
    m = RiskModel.load()
    assert m.scenario_booster.num_feature() == len(FEATURE_NAMES) + len(SCENARIO_CONTEXT)
    req = ScoreRequest(**BASE, user_age_group="45+", coaching={"coached": 1, "caller_identity": "authority"})
    f = build_features(req)
    p_auth = m.scenario_proba(np.array([[f[n] for n in FEATURE_NAMES] + scenario_context("45+", req.at, "authority")]))
    p_rel = m.scenario_proba(np.array([[f[n] for n in FEATURE_NAMES] + scenario_context("45+", req.at, "relative_news")]))
    a1, a3 = m.scenario_classes.index("A1"), m.scenario_classes.index("A3")
    assert p_auth[0][a1] > p_rel[0][a1] and p_rel[0][a3] > p_auth[0][a3]


def test_generator_answers_identity_after_coaching_and_mostly_truthful_or_other():
    from data.generate import CALLER_IDENTITY, P_IDENTITY_TRUTHFUL, caller_identity
    assert set(CALLER_IDENTITY.values()) <= set(get_args(CallerIdentity))
    answers = [caller_identity("A1", f"s{i}") for i in range(2000)]
    assert set(answers) == {"authority", "other"}
    assert abs(answers.count("authority") / 2000 - P_IDENTITY_TRUTHFUL) < 0.04
    assert caller_identity("B4", "s7") == caller_identity("B4", "s7")  # deterministic per session, own RNG
