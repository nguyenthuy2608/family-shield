"""Train LightGBM (monotone) on semi-real data -> risk/models/<version>/.

python -m train.train  (needs BERKA_DIR; fan-in from committed data/aml_fanin.json)
"""
import json
import os
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from app.features import FEATURE_NAMES, MONOTONE, SCENARIO_CONTEXT, build_features, scenario_context
from app.model import MODEL_DIR
from app.scenarios import load_scenarios
from app.schemas import ScoreRequest

ALERT_RATES = {"MEDIUM": 0.03, "HIGH": 0.005, "CRITICAL": 0.002}  # spec §7, on normal transfers
PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=15, min_data_in_leaf=200, feature_fraction=0.6,
              bagging_fraction=1.0, bagging_freq=1, lambda_l1=2.0, lambda_l2=10.0, scale_pos_weight=1.0,
              monotone_constraints_method="advanced", verbose=-1, seed=0, deterministic=True, num_threads=4)
# ^ random search 30 configs (reports/search.json) rank 1; 5 seeds: primary .8408 ± .009 (reports/stability.json)
SEED = 42
# shortcut: 25% of users carry a scam session (spec says ~1.5%) | upgrade: real prevalence from MoMo labels; report precision at true prevalence
TRAIN_SCAM_USER_FRAC = 0.25  # see ledger ruling: recall/FPR gates do not depend on prevalence
# Berka pays fixed payees (0.9% of transfers go to a new recipient); a P2P wallet is assumed at 20%.
# Real normal rows to new recipients are re-weighted to that share (importance weighting, DATA_CARD).
TARGET_NEW_RECIPIENT_SHARE = 0.20
TARGET_ORG_SHARE = 0.20
HARD_NEG_WEIGHT = 3.0  # N1-N6 are ~0.5% of rows each; up-weighted so the model learns them (Task 3c)


def sample_weights(df: pd.DataFrame) -> np.ndarray:
    normal = (df.scenario == "normal").values
    new = np.array([bool(r["is_new_recipient"]) for r in df.request])
    w = np.ones(len(df))
    n_new, n_old = (normal & new).sum(), (normal & ~new).sum()
    if n_new and n_old:
        t = TARGET_NEW_RECIPIENT_SHARE
        w[normal & new] = t * n_old / ((1 - t) * n_new)
    # Berka pays organisations (bills, insurance, loans) in ~65% of transfers; a P2P wallet's transfer stream
    # has far fewer (bills go through bill-pay). Re-weight normal org rows to TARGET_ORG_SHARE (assumption).
    org = np.array([bool(r.get("recipient_is_registered_org")) for r in df.request])
    w_org, w_rest = w[normal & org].sum(), w[normal & ~org].sum()
    if w_org and w_rest:
        t = TARGET_ORG_SHARE
        w[normal & org] *= t * w_rest / ((1 - t) * w_org)
    w[df.scenario.str.startswith("N").values] = HARD_NEG_WEIGHT
    return w


def weighted_quantile(x: np.ndarray, w: np.ndarray, q: float) -> float:
    order = np.argsort(x)
    cw = np.cumsum(w[order])
    return float(x[order][np.searchsorted(cw, q * cw[-1])])


def featurize(df: pd.DataFrame) -> np.ndarray:
    return np.array([[v for v in build_features(ScoreRequest(**r)).values()] for r in df.request], dtype=float)


def context_matrix(df: pd.DataFrame) -> np.ndarray:
    """Scenario-model context per row, read from the request exactly as the scorer does."""
    reqs = [ScoreRequest(**r) for r in df.request]
    return np.array([scenario_context(q.user_age_group, q.at, q.coaching.caller_identity) for q in reqs], dtype=float)


def thresholds(raw_normal: np.ndarray, raw_all: np.ndarray, w_normal: np.ndarray | None = None) -> list[float]:
    w = np.ones(len(raw_normal)) if w_normal is None else w_normal
    t = [weighted_quantile(raw_normal, w, 1 - ALERT_RATES[k]) for k in ("MEDIUM", "HIGH", "CRITICAL")]
    for i in (1, 2):  # strictly increasing even with ties
        t[i] = max(t[i], t[i - 1] + 1e-6)
    lo = min(float(raw_all.min()), t[0] - 1.0)
    hi = max(float(raw_all.max()), t[2] + 1.0)
    return [lo, *t, hi]


def train(train_df: pd.DataFrame, val_df: pd.DataFrame, out_dir: str | Path, version: str = "v1",
          params: dict | None = None, X_train=None, X_val=None) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    X_tr = featurize(train_df) if X_train is None else X_train
    X_va = featurize(val_df) if X_val is None else X_val
    p = {**PARAMS, **(params or {}), "monotone_constraints": [MONOTONE[n] for n in FEATURE_NAMES]}
    w_tr, w_va = sample_weights(train_df), sample_weights(val_df)
    dtr = lgb.Dataset(X_tr, train_df.label.values, weight=w_tr, feature_name=FEATURE_NAMES, free_raw_data=False)
    dva = lgb.Dataset(X_va, val_df.label.values, weight=w_va, reference=dtr)
    booster = lgb.train(p, dtr, num_boost_round=2000, valid_sets=[dva],
                        callbacks=[lgb.early_stopping(100, verbose=False)])

    raw_va = booster.predict(X_va, raw_score=True)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(raw_va, val_df.label.values, sample_weight=w_va)
    normal = (val_df.scenario == "normal").values
    knots = thresholds(raw_va[normal], raw_va, w_va[normal])

    booster.save_model(str(out / "model.txt"))
    _train_scenario_model(train_df, val_df, X_tr, X_va, out)
    (out / "features.json").write_text(json.dumps({"version": version, "features": FEATURE_NAMES,
                                                   "monotone": MONOTONE}, indent=1), encoding="utf-8")
    (out / "thresholds.json").write_text(json.dumps({"alert_rates": ALERT_RATES, "raw": knots[1:4], "knots": knots,
                                                     "scores": [0, 30, 60, 80, 100]}, indent=1), encoding="utf-8")
    (out / "calibration.json").write_text(json.dumps({"x": iso.X_thresholds_.tolist(), "y": iso.y_thresholds_.tolist()}),
                                          encoding="utf-8")
    return {"best_iteration": booster.best_iteration, "n_train": len(train_df), "n_val": len(val_df)}


SCENARIO_PARAMS = dict(objective="multiclass", learning_rate=0.05, num_leaves=31, min_data_in_leaf=10,
                       feature_fraction=0.9, lambda_l2=1.0, verbose=-1, seed=0, deterministic=True, num_threads=4)


def _train_scenario_model(train_df, val_df, X_tr, X_va, out: Path) -> None:
    """Multiclass LightGBM on scam rows (label = scenario code) for likely_scenario (Task 3d)."""
    classes = [s.code for s in load_scenarios() if s.group != "neg"]
    idx = {c: i for i, c in enumerate(classes)}
    tr = train_df.scenario.isin(classes).values
    va = val_df.scenario.isin(classes).values
    if len(set(train_df.scenario[tr])) < 2:
        return
    C_tr, C_va = np.hstack([X_tr[tr], context_matrix(train_df[tr])]), np.hstack([X_va[va], context_matrix(val_df[va])])
    dtr = lgb.Dataset(C_tr, train_df.scenario[tr].map(idx).values, feature_name=FEATURE_NAMES + SCENARIO_CONTEXT)
    p = {**SCENARIO_PARAMS, "num_class": len(classes)}
    valid = [lgb.Dataset(C_va, val_df.scenario[va].map(idx).values, reference=dtr)] if va.any() else []
    cb = [lgb.early_stopping(50, verbose=False)] if valid else []
    b = lgb.train(p, dtr, num_boost_round=500 if valid else 100, valid_sets=valid, callbacks=cb)
    b.save_model(str(out / "scenario_model.txt"))
    (out / "scenario.json").write_text(json.dumps({"classes": classes, "context": SCENARIO_CONTEXT}), encoding="utf-8")


def build_dataset(seed: int = SEED, scam_user_frac: float = TRAIN_SCAM_USER_FRAC) -> pd.DataFrame:
    from data.aml import load_profiles
    from data.berka import load_timelines
    from data.generate import generate

    berka = load_timelines(os.environ.get("BERKA_DIR"), days=365)
    return generate(berka, load_profiles(), seed=seed, scam_user_frac=scam_user_frac)


if __name__ == "__main__":
    from data.generate import split_by_user

    df = build_dataset()
    tr, va, te = split_by_user(df, seed=SEED)
    scam_users = df[df.scenario.isin({"A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "X1"})].user_id.nunique()
    print(f"rows={len(df)} users={df.user_id.nunique()} scam_users={scam_users} label_rate={df.label.mean():.4f}")
    info = train(tr, va, Path(sys.argv[1]) if len(sys.argv) > 1 else MODEL_DIR, version=MODEL_DIR.name)
    print(info)
