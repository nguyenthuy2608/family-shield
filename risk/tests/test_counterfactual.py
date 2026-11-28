import json
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from app import counterfactual, scorer
from app.model import RiskModel
from app.schemas import ScoreRequest

SCENES = json.loads((Path(__file__).resolve().parent.parent / "demo" / "scenes.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load())


def test_scene1_has_call_counterfactual_not_above_original():
    req = ScoreRequest(**SCENES["scene1"]["steps"][0]["request"])
    r = scorer.score_request(req)
    cfs = counterfactual.counterfactuals(req, r.score)
    assert 1 <= len(cfs) <= 2
    call = next(c for c in cfs if c["signal"] == "on_call")
    assert call["score"] <= r.score and call["text"].startswith("Nếu không đang nghe điện thoại")


def test_score_response_carries_counterfactuals_only_at_high():
    hi = scorer.score_request(ScoreRequest(**SCENES["scene1"]["steps"][0]["request"]))
    assert hi.counterfactuals and all(isinstance(t, str) for t in hi.counterfactuals)
    low = scorer.score_request(ScoreRequest(at="2026-12-01T10:00:00", amount=200_000, balance=5_000_000))
    assert low.counterfactuals is None


@settings(max_examples=60, deadline=None)
@given(amount=st.integers(1_000_000, 100_000_000), on_call=st.booleans(), remote=st.booleans(), pasted=st.booleans())
def test_counterfactual_never_raises_score(amount, on_call, remote, pasted):
    req = ScoreRequest(at="2026-12-01T21:00:00", amount=amount, balance=amount, is_new_recipient=True, on_call=on_call,
                       remote_access_app=remote, pasted_account=pasted, recipient_account_age_days=3,
                       recipient_unique_senders_24h=6)
    base = scorer.score_request(req).score
    for c in counterfactual.counterfactuals(req, base):
        assert c["score"] <= base


def test_brief_includes_counterfactuals(monkeypatch):
    from app import assist
    from app.agents import context
    from tests.test_agents_core import make_ctx
    monkeypatch.setenv("AGENT_CONTEXT_SECRET", "s")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    ctx = make_ctx(counterfactuals=["Nếu không đang nghe điện thoại, rủi ro còn HIGH (72 điểm)."])
    assert assist.brief(ctx, context.sign(ctx))["what_if"][0].startswith("Nếu không đang nghe")
