"""Task 3d.3: isotonic vs Platt on dev out-of-fold raw scores (cross-fit by user), and FPR by age group.

python -m eval.calibration -> reports/calibration.json
"""
import json

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from eval.diagnose import SCAM
from eval.harness import HIGH, REPORTS


def reliability(p: np.ndarray, y: np.ndarray, bins: int = 10) -> list[dict]:
    edges = np.quantile(p, np.linspace(0, 1, bins + 1))
    idx = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, bins - 1)
    return [{"p_mean": round(float(p[idx == b].mean()), 5), "y_rate": round(float(y[idx == b].mean()), 5),
             "n": int((idx == b).sum())} for b in range(bins) if (idx == b).any()]


def compare_calibrators(scored: pd.DataFrame, seed: int = 0) -> dict:
    users = scored.user_id.unique()
    rng = np.random.default_rng(seed)
    half = set(rng.choice(users, size=len(users) // 2, replace=False))
    a = scored.user_id.isin(half).values
    y = scored.scenario.isin(SCAM).values.astype(float)
    raw = scored.raw.values
    out = {}
    for name, make in {"isotonic": lambda: IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1),
                       "platt": lambda: LogisticRegression(C=1e6)}.items():
        p = np.zeros(len(raw))
        for fit_m, ev_m in ((a, ~a), (~a, a)):
            m = make()
            if name == "platt":
                m.fit(raw[fit_m, None], y[fit_m])
                p[ev_m] = m.predict_proba(raw[ev_m, None])[:, 1]
            else:
                m.fit(raw[fit_m], y[fit_m])
                p[ev_m] = m.predict(raw[ev_m])
        out[name] = {"brier": round(float(np.mean((p - y) ** 2)), 6), "reliability": reliability(p, y)}
    out["chosen"] = min(("isotonic", "platt"), key=lambda k: out[k]["brier"])
    return out


def age_fpr_check(scored: pd.DataFrame, ratio: float = 2.0) -> dict:
    normal = scored[scored.scenario == "normal"]
    hi = normal.level.isin(HIGH)
    overall = float(hi.mean())
    by_age = {k: round(float(v), 5) for k, v in hi.groupby(normal.age_group).mean().items()}
    flagged = [k for k, v in by_age.items() if overall and (v > ratio * overall or v < overall / ratio)]
    return {"overall": round(overall, 5), "by_age": by_age, "deviates_more_than_2x": flagged}


if __name__ == "__main__":
    from eval.harness import _freeze_holdout, evaluate, load_case_bank
    from train.train import build_dataset, featurize
    df = build_dataset()
    X = featurize(df)
    _, scored, _ = evaluate(df, X, "dev", load_case_bank(), loso=False, holdout_users=_freeze_holdout(df))
    res = {"calibration": compare_calibrators(scored), "age_fpr": age_fpr_check(scored)}
    (REPORTS / "calibration.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps({k: (v if k != "calibration" else {n: v[n]["brier"] for n in ("isotonic", "platt")})
                      for k, v in res.items()}, indent=1))
