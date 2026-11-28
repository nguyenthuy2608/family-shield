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
              "loso_signal_family", "loso_signal_family_recall", "recall_by_n_signals",
              "fpr_high_real_berka", "fpr_high_wallet_weighted", "fpr_hard_negatives_mean", "scenario_acc",
              "fpr_high_hard_negatives_risky", "reason_precision", "amount_weighted_recall",
              "case_bank_recall_high", "case_bank_adaptive_recall", "b1_step_caught_median", "latency_p95_ms",
              "gates", "saturated", "saturated_metrics", "benchmark_version"]:
        assert k in sc, k
    assert set(sc["gates"]) == {"a1_recall", "fpr", "latency", "hard_negatives"}
    assert set(sc["loso_recall"]) == set(SCAM)
    assert set(sc["loso_signal_family"]) == {"device", "chain", "recipient", "family"}
    assert sc["primary"] == primary(sc)


def test_primary_formula():
    sc = {"loso_signal_family_recall": 0.8, "case_bank_adaptive_recall": 0.6, "fpr_high_real_berka": 0.005,
          "fpr_hard_negatives_mean": 0.3, "scenario_acc": 0.5, "pr_auc": 0.9}
    expect = 0.25 * 0.8 + 0.20 * 0.6 + 0.20 * 0.5 + 0.20 * 0.7 + 0.10 * 0.5 + 0.05 * 0.9
    assert primary(sc) == round(expect, 4)
    assert primary({**sc, "fpr_high_real_berka": 0.03}) == round(expect - 0.20 * 0.5, 4)


def test_saturation_flag():
    from eval.harness import saturation
    flag, names = saturation({"pr_auc": 0.995, "recall_at_1pct": 0.7, "recall_by_scenario": {"A1": 1.0, "B2": 0.5},
                              "loso_signal_family_recall": 0.6, "case_bank_adaptive_recall": 0.8})
    assert flag and set(names) == {"pr_auc", "recall_by_scenario.A1"}
    assert saturation({"pr_auc": 0.9, "recall_at_1pct": 0.7, "recall_by_scenario": {"A1": 0.9},
                       "loso_signal_family_recall": 0.6, "case_bank_adaptive_recall": 0.8}) == (False, [])


def test_hard_negative_gate():
    from eval.harness import gates
    base = {"recall_by_scenario": {"A1": 0.95}, "fpr_high_real_berka": 0.005, "latency_p95_ms": 5,
            "fpr_high_hard_negatives": {"N1": 0.1, "N2": 0.2}, "fpr_high_hard_negatives_risky": {"N1": 0.9}}
    assert gates(base)["hard_negatives"]
    assert not gates({**base, "fpr_high_hard_negatives": {"N1": 0.1, "N2": 0.21}})["hard_negatives"]


def test_adaptive_case_variants():
    from eval.harness import adaptive_variants
    case = load_case_bank()[1]  # C02: on call, topup
    hung, old = adaptive_variants(case)
    assert all(not s.get("on_call") for s in hung["steps"])
    assert all(s["recipient_account_age_days"] >= 1000 and s["recipient_unique_senders_24h"] <= 1 for s in old["steps"])
    assert case["steps"][0]["on_call"]  # original untouched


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


def test_reason_quality_on_handmade_rows():
    import pandas as pd
    from eval.harness import reason_quality, true_codes
    base = {n: 0.0 for n in FEATURE_NAMES}
    base.update(recipient_account_age_days=365.0, chain_len=1.0, growth_ratio=1.0, monotonic_frac=1.0, rapid_debits=1.0,
                hour=23.0, amount_vs_user_p90=1.0, amount_vs_user_max=1.0, velocity_7d_vs_30d=1.0)
    a1 = {**base, "scenario": "A1", "on_call": 1.0, "is_new_recipient": 1.0, "level": "CRITICAL",
          "reason_codes": ["ON_CALL_DURING_TRANSFER", "LATE_NIGHT"]}
    assert true_codes(pd.Series(a1)) == {"ON_CALL_DURING_TRANSFER", "NEW_RECIPIENT"}  # late hour = coincidence
    prec, rec = reason_quality(pd.DataFrame([a1]))
    assert prec == 0.5 and rec == 0.5


def test_amount_weighted_recall():
    import pandas as pd
    from eval.harness import amount_metrics
    df = pd.DataFrame({"scenario": ["A1", "A1", "normal"], "amount": [100, 300, 50], "level": ["HIGH", "LOW", "HIGH"]})
    awr, prevented = amount_metrics(df)
    assert awr == 0.25 and prevented == 100


def test_search_configs_and_bootstrap(run):
    from eval.search import SPACE, bootstrap_ci, sample_configs
    a, b = sample_configs(5, seed=1), sample_configs(5, seed=1)
    assert a == b and all(cfg[k] in SPACE[k] for cfg in a for k in SPACE)
    _, scored, _ = run
    ci = bootstrap_ci(scored, n=30)
    for k in ("pr_auc", "recall", "fpr"):
        lo, hi = ci[k]["ci95"]
        assert lo <= ci[k]["mean"] <= hi


def test_compare_baselines_run_on_fixture(data):
    from eval.compare import ABLATION, _fit_eval, _summary, candidates, drop_family
    df, X = data
    tr, va = _inner_split(df, 0)
    ev = ~(tr | va) | va  # any rows; smoke test of the pipeline
    for name in ("rules", "logistic_regression"):
        s, _ = _fit_eval(name, candidates()[name], df, X, tr, va, va)
        res = _summary(s)
        assert 0 <= res["pr_auc"] <= 1 and set(s.level) <= {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    Xn = drop_family(X, "device")
    assert (Xn[:, FEATURE_NAMES.index("on_call")] == 0).all()
    assert set(ABLATION) == {"transaction", "chain", "recipient", "device", "family", "coaching", "user_behaviour",
                             "recipient_risk_only"}


def test_calibration_compare_and_age_check(run):
    from eval.calibration import age_fpr_check, compare_calibrators
    _, scored, _ = run
    c = compare_calibrators(scored)
    assert c["chosen"] in {"isotonic", "platt"} and c["isotonic"]["brier"] >= 0
    a = age_fpr_check(scored)
    assert set(a["by_age"]) <= {"18-22", "23-44", "45+"}


def test_adaptive_table_on_fixture(data):
    from eval.adaptive import VARIANTS, _split, adaptive_table
    df, X = data
    tr, va = _inner_split(df, 0)
    m = fit(df[tr], df[va], X[tr], X[va])
    t = adaptive_table(m, df[df.scenario.isin(SCAM)].head(60))
    assert set(VARIANTS) <= set(t) and all(0 <= v <= 1 for v in t.values())
    r = df[df.scenario == "A1"].request.iloc[0]
    parts = _split(r)
    assert len(parts) == 3 and sum(p["amount"] for p in parts) <= r["amount"]
    assert [len(p["recent_to_recipient"]) - len(r["recent_to_recipient"]) for p in parts] == [0, 1, 2]


def test_true_codes_use_recorded_signals():
    import pandas as pd
    from eval.harness import true_codes
    base = {n: 0.0 for n in FEATURE_NAMES}
    base.update(recipient_account_age_days=3.0, chain_len=1.0, growth_ratio=1.0, monotonic_frac=1.0, rapid_debits=1.0,
                hour=23.0, amount_vs_user_p90=1.0, amount_vs_user_max=3.0, velocity_7d_vs_30d=1.0, amount_to_balance=0.9,
                is_new_recipient=1.0)
    row = pd.Series({**base, "scenario": "A3", "true_signals": ["amount", "recipient", "is_new_recipient"]})
    assert true_codes(row) == {"UNUSUAL_AMOUNT", "HIGH_AMOUNT_RATIO", "NEW_RECIPIENT_ACCOUNT", "NEW_RECIPIENT"}
