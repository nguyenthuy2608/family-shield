import json

import numpy as np
import pytest

from app import scorer
from app.features import FEATURE_NAMES
from app.schemas import ScoreRequest
from data.generate import generate
from eval import diagnose
from eval.diagnose import SCAM
from eval.harness import case_requests, evaluate, fit, load_case_bank, primary, score_rows, _inner_split
from tests.conftest import FANIN, make_berka_like
from train.train import featurize


@pytest.fixture(scope="module")
def data():
    df = generate(make_berka_like(n_accounts=300), FANIN, seed=21, demo_copies=3, scam_user_frac=0.3)
    return df, featurize(df)


@pytest.fixture(scope="module")
def run(data):
    df, X = data
    return evaluate(df, X, "dev", load_case_bank(), folds=2)


def test_scorecard_fields(run):
    sc, scored, _ = run
    for k in ["pr_auc", "recall_at_1pct", "recall_by_scenario", "loso_recall", "loso_recall_mean",
              "fpr_high_real_berka", "fpr_high_wallet_weighted", "case_bank_recall_high", "b1_step_caught_median", "latency_p95_ms", "gates"]:
        assert k in sc
    assert set(sc["gates"]) == {"a1_recall", "fpr", "latency"}
    assert set(sc["loso_recall"]) == set(SCAM)
    assert sc["primary"] == primary(sc)
    assert len(scored) == scored.session_id.size


def test_primary_formula():
    sc = {"loso_recall_mean": 0.8, "fpr_high_real_berka": 0.005, "case_bank_recall_high": 0.6, "pr_auc": 0.9}
    assert primary(sc) == round(0.35 * 0.8 + 0.25 * 0.5 + 0.25 * 0.6 + 0.15 * 0.9, 4)
    assert primary({**sc, "fpr_high_real_berka": 0.03}) == round(0.35 * 0.8 + 0.25 * 0.6 + 0.15 * 0.9, 4)


def test_trace_files(run, tmp_path):
    sc, scored, missed = run
    sc = {**sc, "run_id": "t"}
    diagnose.write(tmp_path, sc, scored, missed)
    assert {"fn.parquet", "fp.parquet", "slices.json", "diagnosis.md"} <= {p.name for p in tmp_path.iterdir()}
    sl = json.loads((tmp_path / "slices.json").read_text())
    assert {"fn", "fp", "case_bank_missed"} <= set(sl)
    assert "## FP" in (tmp_path / "diagnosis.md").read_text()


def test_batch_scoring_matches_scorer(data, monkeypatch):
    df, X = data
    tr, va = _inner_split(df, 0)
    m = fit(df[tr], df[va], X[tr], X[va])
    sample = df.sample(40, random_state=0)
    batch = score_rows(m, X[sample.index.values], sample)
    monkeypatch.setattr(scorer, "_model", m)
    for (_, row), r in zip(batch.iterrows(), sample.request):
        out = scorer.score_request(ScoreRequest(**r))
        assert (out.score, out.reason_codes) == (row.score, row.reason_codes)


def test_broken_feature_is_top_fp_slice(data):
    """Upstream bug flags every recipient for young users -> diagnosis names that signal as worst FP slice."""
    df, X = data
    tr, va = _inner_split(df, 0)
    m = fit(df[tr], df[va], X[tr], X[va])
    Xb = X.copy()
    broken = ((df.scenario == "normal") & (df.age_group == "18-22")).values
    Xb[broken, FEATURE_NAMES.index("recipient_flagged")] = 1.0
    sl = diagnose.slices(score_rows(m, Xb, df), [])
    top = [r["slice"] for r in diagnose._worst(sl["fp"])]
    assert top[0] in {"signal:recipient_flagged=present", "age_group=18-22"}  # same corrupted rows
    assert {"signal:recipient_flagged=present", "age_group=18-22"} <= set(top)
    clean = diagnose.slices(score_rows(m, X, df), [])
    assert all(r["slice"] != "signal:recipient_flagged=present" for r in diagnose._worst(clean["fp"]))


def test_fp_shap_points_at_corrupted_feature(data):
    df, X = data
    tr, va = _inner_split(df, 0)
    m = fit(df[tr], df[va], X[tr], X[va])
    Xb = X.copy()
    # upstream bug: recipient age sent as 0 for young users
    Xb[((df.scenario == "normal") & (df.age_group == "18-22")).values, FEATURE_NAMES.index("recipient_account_age_days")] = 0.0
    scored = score_rows(m, Xb, df)
    fp_rows = scored[~scored.scenario.isin(SCAM) & scored.level.isin(["HIGH", "CRITICAL"])]
    negatives = scored[~scored.scenario.isin(SCAM)]
    assert diagnose._mean_shap(fp_rows, negatives)[0][0] == "recipient_account_age_days"


def test_case_bank_valid():
    cases = load_case_bank()
    assert 20 <= len(cases) <= 30
    assert len({c["id"] for c in cases}) == len(cases)
    for c in cases:
        assert c["scenario"] in SCAM and c["source"].startswith("https://")
        reqs = case_requests(c)
        assert len(reqs) == len(c["steps"])
        for r in reqs:
            ScoreRequest(**r)
    b1 = next(c for c in cases if c["id"] == "C16")
    last = case_requests(b1)[-1]
    assert [t["direction"] for t in last["recent_to_recipient"]] == ["in", "out", "out", "out"]
    assert np.all(np.diff([t["at"].timestamp() for t in last["recent_to_recipient"]]) > 0)


def test_batch_likely_matches_scorer(data, monkeypatch):
    df, X = data
    tr, va = _inner_split(df, 0)
    m = fit(df[tr], df[va], X[tr], X[va])
    sample = df[df.scenario.isin(SCAM)].sample(40, random_state=1)
    batch = score_rows(m, X[sample.index.values], sample)
    monkeypatch.setattr(scorer, "_model", m)
    for (_, row), r in zip(batch.iterrows(), sample.request):
        assert scorer.score_request(ScoreRequest(**r)).likely_scenario.code == row.likely
