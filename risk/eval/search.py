"""Task 3d.4: random search over LightGBM params (3-fold CV by user, picked by primary), seed stability,
bootstrap 95% CIs by user.

python -m eval.search search --n 30      -> reports/search.json, top 5 appended to experiments.csv
python -m eval.search stability --seeds 5 -> reports/stability.json (uses best params from search.json)
python -m eval.search bootstrap          -> reports/bootstrap_ci.json (dev OOF rows of the best params)
"""
import argparse
import csv
import json
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from eval.diagnose import SCAM
from eval.harness import BENCHMARK_VERSION, EXPERIMENT_FIELDS, HIGH, REPORTS, _freeze_holdout, evaluate, load_case_bank
from train.train import featurize

SPACE = {
    "num_leaves": [7, 15, 31, 63], "min_data_in_leaf": [20, 50, 100, 200], "learning_rate": [0.02, 0.05, 0.1],
    "feature_fraction": [0.6, 0.8, 0.9, 1.0], "bagging_fraction": [0.6, 0.8, 1.0], "lambda_l1": [0.0, 0.5, 2.0],
    "lambda_l2": [0.0, 1.0, 5.0, 10.0], "scale_pos_weight": [1.0, 2.0, 5.0],
}
KEYS = ["primary", "pr_auc", "loso_signal_family_recall", "case_bank_adaptive_recall", "fpr_high_real_berka",
        "fpr_hard_negatives_mean", "scenario_acc", "amount_weighted_recall"]


def sample_configs(n: int, seed: int = 0) -> list[dict]:
    rng = np.random.default_rng(seed)
    return [{k: (v[int(rng.integers(len(v)))]) for k, v in SPACE.items()} for _ in range(n)]


def bootstrap_ci(scored: pd.DataFrame, n: int = 200, seed: int = 0) -> dict:
    """95% CI by resampling users with replacement: PR-AUC, session recall (>= HIGH), FPR on real Berka rows."""
    rng = np.random.default_rng(seed)
    users = scored.user_id.unique()
    by_user = {u: g for u, g in scored.groupby("user_id")}
    stats = {"pr_auc": [], "recall": [], "fpr": []}
    for _ in range(n):
        s = pd.concat([by_user[u] for u in rng.choice(users, size=len(users))], ignore_index=True)
        y = s.scenario.isin(SCAM).values
        if y.all() or not y.any():
            continue
        hi = s.level.isin(HIGH)
        stats["pr_auc"].append(average_precision_score(y, s.score + 1e-3 * s.raw))
        stats["recall"].append(s[y].assign(hi=hi[y]).groupby("session_id").hi.any().mean())
        stats["fpr"].append(hi[s.scenario == "normal"].mean())
    return {k: {"mean": round(float(np.mean(v)), 4), "ci95": [round(float(np.percentile(v, 2.5)), 4),
                                                             round(float(np.percentile(v, 97.5)), 4)]}
            for k, v in stats.items()}


def _data():
    from train.train import build_dataset
    df = build_dataset()
    return df, featurize(df), _freeze_holdout(df), load_case_bank()


def search(n: int) -> list[dict]:
    df, X, hold, cases = _data()
    results = []
    for i, cfg in enumerate(sample_configs(n)):
        sc, _, _ = evaluate(df, X, "dev", cases, loso=False, params=cfg, holdout_users=hold)
        results.append({"config": cfg, **{k: sc[k] for k in KEYS}, "gates": sc["gates"]})
        print(i, sc["primary"], cfg, flush=True)
    results.sort(key=lambda r: r["primary"], reverse=True)
    (REPORTS / "search.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    with (REPORTS / "experiments.csv").open("a", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=EXPERIMENT_FIELDS)
        for rank, r in enumerate(results[:5], 1):
            w.writerow(dict(run_id=f"search-top{rank}", time=datetime.now().isoformat(timespec="seconds"), split="dev",
                            benchmark_version=BENCHMARK_VERSION, kind="model",
                            hypothesis="random search 30 configs (3-fold CV by user, no scenario LOSO)",
                            change=json.dumps(r["config"]), primary_before="", primary_after=r["primary"],
                            gates=json.dumps(r["gates"]), saturated="", trace_dir="reports/search.json",
                            result=f"search rank {rank}"))
    return results


def stability(seeds: int) -> dict:
    df, X, hold, cases = _data()
    best = json.loads((REPORTS / "search.json").read_text())[0]["config"]
    runs = []
    for s in range(seeds):
        sc, _, _ = evaluate(df, X, "dev", cases, loso=False, params={**best, "seed": s, "bagging_seed": s},
                            holdout_users=hold)
        runs.append({k: sc[k] for k in KEYS})
    out = {"config": best, "seeds": seeds,
           **{k: {"mean": round(float(np.mean([r[k] for r in runs])), 4),
                  "sd": round(float(np.std([r[k] for r in runs], ddof=1)), 4)} for k in KEYS}}
    (REPORTS / "stability.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def bootstrap() -> dict:
    df, X, hold, cases = _data()
    path = REPORTS / "search.json"
    best = json.loads(path.read_text())[0]["config"] if path.exists() else None
    _, scored, _ = evaluate(df, X, "dev", cases, loso=False, params=best, holdout_users=hold)
    out = bootstrap_ci(scored)
    (REPORTS / "bootstrap_ci.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["search", "stability", "bootstrap"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seeds", type=int, default=5)
    a = ap.parse_args()
    out = {"search": lambda: search(a.n)[:5], "stability": lambda: stability(a.seeds), "bootstrap": bootstrap}[a.cmd]()
    print(json.dumps(out, indent=1, default=str)[:3000])
