"""Task 3d.7 model comparison and 3d.8 ablation on benchmark v2 (dev users, 3-fold CV by user).

python -m eval.compare models    -> reports/model_comparison.json
python -m eval.compare ablation  -> reports/ablation.json
"""
import argparse
import json
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.features import FEATURE_NAMES
from app.reasons import apply_floors
from app.rules import level_of, rule_score
from eval.diagnose import SCAM
from eval.harness import HIGH, REPORTS, _freeze_holdout, _inner_split, evaluate, fit, load_case_bank, score_rows
from eval.search import bootstrap_ci
from train.train import ALERT_RATES, featurize, sample_weights, weighted_quantile

# neutral ("absent") values per family, for ablation; None = copy amount_to_balance (cum_out of this transfer only)
ABLATION = {
    "transaction": {"amount_to_balance": 0, "log_amount": 5.7, "amount_vs_user_median": 1, "is_new_recipient": 0,
                    "hour": 12},
    "chain": {"chain_len": 1, "growth_ratio": 1, "monotonic_frac": 1, "cum_out_to_balance": None, "inbound_bait": 0,
              "rapid_debits": 1, "topup_then_out": 0},
    "recipient": {"recipient_account_age_days": 365, "recipient_unique_senders_24h": 0, "recipient_report_count": 0,
                  "recipient_flagged": 0, "recipient_is_registered_org": 0, "recipient_risk": 0.0027},
    "device": {"on_call": 0, "remote_access_app": 0, "pasted_account": 0, "new_device": 0},
    "family": {"family_alert_24h": 0},
    "coaching": {"coached": 0, "secrecy_requested": 0, "urgency_pressure": 0, "note_risky_keyword": 0},
    "recipient_risk_only": {"recipient_risk": 0.0027},  # Task 18: with vs without the AMLworld recipient model
    "user_behaviour": {"amount_vs_user_p90": 1, "amount_vs_user_max": 1, "hour_outside_user_pattern": 0,
                       "velocity_7d_vs_30d": 1, "new_recipient_rate_30d": 0, "dormant_then_large": 0},
}


def drop_family(X: np.ndarray, fam: str) -> np.ndarray:
    Xn = X.copy()
    for name, v in ABLATION[fam].items():
        Xn[:, FEATURE_NAMES.index(name)] = X[:, FEATURE_NAMES.index("amount_to_balance")] if v is None else v
    return Xn


def _levels(raw: np.ndarray, thr: float, crit: float, X: np.ndarray) -> list[str]:
    """Threshold a raw score at the HIGH / CRITICAL alert rates, then apply the same floors as the scorer."""
    out = []
    for r, x in zip(raw, X):
        s = 80 if r >= crit else 60 if r >= thr else 0
        s, _ = apply_floors(dict(zip(FEATURE_NAMES, x)), s, [])
        out.append(level_of(s))
    return out


class _Sk:
    def __init__(self, est):
        self.est = est

    def fit(self, X, y, w):
        last = self.est.steps[-1][0]
        self.est.fit(X, y, **({f"{last}__sample_weight": w} if last != "mlpclassifier" else {}))
        return self

    def raw(self, X):
        return self.est.predict_proba(X)[:, 1]


class _Rules:
    def fit(self, X, y, w):
        return self

    def raw(self, X):
        return np.array([rule_score(dict(zip(FEATURE_NAMES, x)))[0] for x in X], float)


class _Lgb:
    def fit(self, X, y, w, tr=None, va=None, Xtr=None, Xva=None):
        self.m = fit(tr, va, Xtr, Xva)
        return self

    def raw(self, X):
        return self.m.predict_raw(X)


def candidates():
    return {
        "rules": _Rules,
        "logistic_regression": lambda: _Sk(make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0))),
        "mlp": lambda: _Sk(make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=200,
                                                                         early_stopping=True, random_state=0))),
        "lightgbm": _Lgb,
    }


def _fit_eval(name, make, df, X, tr_m, va_m, ev_m):
    tr, va, ev = df[tr_m], df[va_m], df[ev_m]
    m = make()
    if name == "lightgbm":
        m.fit(None, None, None, tr=tr, va=va, Xtr=X[tr_m], Xva=X[va_m])
    else:
        m.fit(X[tr_m], tr.label.values, sample_weights(tr))
    rv = m.raw(X[va_m])
    nv = (va.scenario == "normal").values
    w = sample_weights(va)[nv]
    thr = weighted_quantile(rv[nv], w, 1 - ALERT_RATES["HIGH"])
    crit = weighted_quantile(rv[nv], w, 1 - ALERT_RATES["CRITICAL"])
    re = m.raw(X[ev_m])
    return pd.DataFrame({"user_id": ev.user_id.values, "session_id": ev.session_id.values, "scenario": ev.scenario.values,
                         "raw": re, "level": _levels(re, thr, crit, X[ev_m])}), m


def _summary(s: pd.DataFrame) -> dict:
    y = s.scenario.isin(SCAM).values
    hi = s.level.isin(HIGH)
    neg = s.scenario.str.startswith("N")
    return {"pr_auc": round(float(average_precision_score(y, s.raw)), 4),
            "recall_high": round(float(s[y].assign(hi=hi[y]).groupby("session_id").hi.any().mean()), 4),
            "fpr_high_real_berka": round(float(hi[s.scenario == "normal"].mean()), 5),
            "fpr_hard_negatives_mean": round(float(hi[neg].groupby(s.scenario[neg]).mean().mean()), 4)}


def compare_models(df, X, hold) -> dict:
    pool = ~df.user_id.isin(hold).values
    users = np.array(sorted(df[pool].user_id.unique()))
    np.random.default_rng(42).shuffle(users)
    out = {}
    for name, make in candidates().items():
        parts, model = [], None
        for k in range(3):
            ev = pool & df.user_id.isin(set(users[k::3])).values
            inner = np.flatnonzero(pool & ~ev)
            itr, iva = _inner_split(df.iloc[inner], 43 + k)
            tr_m, va_m = np.zeros(len(df), bool), np.zeros(len(df), bool)
            tr_m[inner[itr]], va_m[inner[iva]] = True, True
            s, model = _fit_eval(name, make, df, X, tr_m, va_m, ev)
            parts.append(s)
        res = _summary(pd.concat(parts, ignore_index=True))
        # LOSO by scenario: train without the code, recall on its pool sessions
        loso = []
        for code in SCAM:
            keep = np.flatnonzero(pool & (df.scenario != code).values)
            itr, iva = _inner_split(df.iloc[keep], 42)
            tr_m, va_m = np.zeros(len(df), bool), np.zeros(len(df), bool)
            tr_m[keep[itr]], va_m[keep[iva]] = True, True
            target = pool & (df.scenario == code).values
            s, _ = _fit_eval(name, make, df, X, tr_m, va_m, target)
            loso.append(s.assign(hi=s.level.isin(HIGH)).groupby("session_id").hi.any().mean())
        res["loso_recall_mean"] = round(float(np.mean(loso)), 4)
        x1 = X[:1]
        t0 = time.perf_counter()
        for _ in range(200):
            model.raw(x1)
        res["latency_ms_per_tx"] = round((time.perf_counter() - t0) / 200 * 1000, 3)
        res["explainable"] = {"rules": "yes (rule weights)", "logistic_regression": "yes (coefficients)",
                              "mlp": "no (needs post-hoc explainer)",
                              "lightgbm": "yes (exact TreeSHAP via pred_contrib)"}[name]
        out[name] = res
        print(name, res, flush=True)
    return out


def ablation(df, X, hold, cases) -> dict:
    base, base_scored, _ = evaluate(df, X, "dev", cases, loso=False, holdout_users=hold)
    keys = ["primary", "pr_auc", "loso_signal_family_recall", "case_bank_adaptive_recall", "fpr_high_real_berka",
            "fpr_hard_negatives_mean", "scenario_acc", "amount_weighted_recall"]
    out = {"baseline": {**{k: base[k] for k in keys}, "ci": bootstrap_ci(base_scored)}}
    for fam in ABLATION:
        sc, scored, _ = evaluate(df, drop_family(X, fam), "dev", cases, loso=False, holdout_users=hold)
        out[fam] = {**{k: sc[k] for k in keys}, **{f"delta_{k}": round(sc[k] - base[k], 4) for k in keys},
                    "ci": bootstrap_ci(scored)}
        print(fam, {k: out[fam][f"delta_{k}"] for k in ("primary", "pr_auc", "fpr_hard_negatives_mean")}, flush=True)
    return out


if __name__ == "__main__":
    from train.train import build_dataset
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["models", "ablation"])
    a = ap.parse_args()
    df = build_dataset()
    X = featurize(df)
    hold = _freeze_holdout(df)
    if a.cmd == "models":
        res = compare_models(df, X, hold)
        (REPORTS / "model_comparison.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    else:
        res = ablation(df, X, hold, load_case_bank())
        (REPORTS / "ablation.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
