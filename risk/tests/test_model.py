import json

import pytest
from hypothesis import given, settings, strategies as st

from app import scorer
from app.features import FEATURE_NAMES, MONOTONE
from app.model import RiskModel, try_load
from app.schemas import ScoreRequest
from data.generate import generate, split_by_user
from tests.conftest import FANIN, make_berka_like
from train.train import train

FILES = {"model.txt", "features.json", "calibration.json", "thresholds.json"}


@pytest.fixture(scope="module")
def model_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("model")
    df = generate(make_berka_like(n_accounts=300), FANIN, seed=11, demo_copies=5, scam_user_frac=0.3)
    tr, va, _ = split_by_user(df, seed=11)
    train(tr, va, d, version="test")
    return d


def test_artifacts_written(model_dir):
    assert FILES <= {p.name for p in model_dir.iterdir()}
    th = json.loads((model_dir / "thresholds.json").read_text())
    assert th["raw"][0] < th["raw"][1] < th["raw"][2]
    assert json.loads((model_dir / "features.json").read_text())["features"] == FEATURE_NAMES


def test_predict_range_and_contrib(model_dir):
    m = RiskModel.load(model_dir)
    f = {n: 0.0 for n in FEATURE_NAMES}
    score, contrib = m.predict(f)
    assert 0 <= score <= 100
    assert set(contrib) == set(FEATURE_NAMES)
    assert m.version == "test"


_m = None


def _model(model_dir):
    global _m
    _m = _m or RiskModel.load(model_dir)
    return _m


feature_values = st.fixed_dictionaries({n: st.floats(0, 50) for n in FEATURE_NAMES})


@settings(max_examples=150, deadline=None)
@given(f=feature_values, name=st.sampled_from([n for n, s in MONOTONE.items() if s != 0]), bump=st.floats(0.01, 100))
def test_monotone_features_never_lower_score(model_dir, f, name, bump):
    m = _model(model_dir)
    before, _ = m.predict(f)
    g = dict(f)
    g[name] = f[name] + bump * MONOTONE[name]
    after, _ = m.predict(g)
    assert after >= before


def test_corrupt_model_falls_back_to_rules(model_dir, tmp_path, monkeypatch):
    for p in model_dir.iterdir():
        (tmp_path / p.name).write_bytes(p.read_bytes())
    (tmp_path / "model.txt").write_text("garbage", encoding="utf-8")
    m = try_load(tmp_path)
    assert m is None
    monkeypatch.setattr(scorer, "_model", m)
    r = scorer.score_request(ScoreRequest(at="2026-12-01T10:00:00", amount=300_000, balance=5_000_000))
    assert r.engine == "rules"


def test_scorer_uses_model_when_loaded(model_dir, monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load(model_dir))
    r = scorer.score_request(ScoreRequest(at="2026-12-01T10:00:00", amount=300_000, balance=5_000_000))
    assert r.engine == "model" and r.model_version == "test"


def test_normal_new_recipient_weights_hit_target_share():
    import numpy as np
    from train.train import TARGET_NEW_RECIPIENT_SHARE, sample_weights
    df = generate(make_berka_like(n_accounts=100), FANIN, seed=3, demo_copies=0, scam_user_frac=0.1)
    w = sample_weights(df)
    normal = (df.scenario == "normal").values
    new = np.array([r["is_new_recipient"] for r in df.request])
    share = w[normal & new].sum() / w[normal].sum()
    assert abs(share - TARGET_NEW_RECIPIENT_SHARE) < 1e-6
    from train.train import HARD_NEG_WEIGHT
    hard = df.scenario.str.startswith("N").values
    assert (w[hard] == HARD_NEG_WEIGHT).all()
    assert (w[~normal & ~hard] == 1).all()


def test_weighted_quantile():
    import numpy as np
    from train.train import weighted_quantile
    x = np.array([0.0, 1.0, 2.0, 3.0])
    assert weighted_quantile(x, np.ones(4), 0.5) in (1.0, 2.0)
    assert weighted_quantile(x, np.array([1, 1, 1, 100.0]), 0.5) == 3.0


def test_scenario_model_written_and_used(model_dir, monkeypatch):
    from app.scenarios import load_scenarios
    assert (model_dir / "scenario_model.txt").exists()
    m = RiskModel.load(model_dir)
    f = {n: 0.0 for n in FEATURE_NAMES}
    f.update(on_call=1.0, amount_to_balance=0.95, is_new_recipient=1.0, recipient_account_age_days=3.0)
    ls = m.likely(f)
    assert ls.code is None or ls.code in {s.code for s in load_scenarios() if s.group != "neg"}
    assert ls.match in {"high", "medium", "none"}


def test_scenario_model_corrupt_falls_back_to_rule_table(model_dir, tmp_path, monkeypatch):
    for p in model_dir.iterdir():
        (tmp_path / p.name).write_bytes(p.read_bytes())
    (tmp_path / "scenario_model.txt").write_text("garbage", encoding="utf-8")
    m = RiskModel.load(tmp_path)  # main model still loads
    assert m.scenario_booster is None
    monkeypatch.setattr(scorer, "_model", m)
    r = scorer.score_request(ScoreRequest(at="2026-12-01T21:30:00", amount=48_500_000, balance=50_000_000,
                                          is_new_recipient=True, on_call=True, recipient_account_age_days=3,
                                          recipient_unique_senders_24h=8))
    assert r.engine == "model" and r.likely_scenario.code == "A1"  # rule table


def test_normal_org_weights_hit_target_share():
    import numpy as np
    from train.train import TARGET_ORG_SHARE, sample_weights
    df = generate(make_berka_like(n_accounts=100), FANIN, seed=4, demo_copies=0, scam_user_frac=0.1)
    df.loc[df.index[:200], "request"] = [dict(r, recipient_is_registered_org=True) for r in df.request[:200]]
    w = sample_weights(df)
    normal = (df.scenario == "normal").values
    org = np.array([bool(r.get("recipient_is_registered_org")) for r in df.request])
    share = w[normal & org].sum() / w[normal].sum()
    assert abs(share - TARGET_ORG_SHARE) < 1e-6
