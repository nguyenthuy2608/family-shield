"""Task 18: recipient-risk model on IBM AMLworld HI-Small (labels = account received laundering money that day).

python -m train.recipient  -> risk/models/recipient_v1/{model.txt, meta.json}
Split by account (70/15/15, seed 42). Serving model uses only fields api/ can send in ScoreRequest
(unique senders, unique receivers, pass-through); a richer offline model (+ hold time, age) is reported for reference.
"""
import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

OUT = Path(__file__).resolve().parent.parent / "models" / "recipient_v1"
DAYS = Path(__file__).resolve().parent.parent / "data" / "generated" / "aml_recipient_days.parquet"
SERVING = ["senders", "receivers", "passthrough"]
OFFLINE = SERVING + ["hold_hours", "age_days"]
MONOTONE = {"senders": 1, "receivers": 0, "passthrough": 1, "hold_hours": 0, "age_days": 0}
PARAMS = dict(objective="binary", learning_rate=0.05, num_leaves=15, min_data_in_leaf=200, feature_fraction=1.0,
              lambda_l2=1.0, verbose=-1, seed=0, deterministic=True, num_threads=4)


def split_accounts(f: pd.DataFrame, seed: int = 42):
    acc = np.array(sorted(f.acc.unique()))
    np.random.default_rng(seed).shuffle(acc)
    a, b = int(0.7 * len(acc)), int(0.85 * len(acc))
    parts = [set(acc[:a]), set(acc[a:b]), set(acc[b:])]
    return tuple(f.acc.isin(p).values for p in parts)


def fit(f: pd.DataFrame, feats: list[str], tr, va) -> lgb.Booster:
    p = {**PARAMS, "monotone_constraints": [MONOTONE[c] for c in feats]}
    dtr = lgb.Dataset(f.loc[tr, feats].values, f.label.values[tr], feature_name=feats)
    dva = lgb.Dataset(f.loc[va, feats].values, f.label.values[va], reference=dtr)
    return lgb.train(p, dtr, num_boost_round=1000, valid_sets=[dva], callbacks=[lgb.early_stopping(50, verbose=False)])


def train_all(f: pd.DataFrame, out: Path = OUT) -> dict:
    tr, va, te = split_accounts(f)
    y = f.label.values[te]
    res = {"rows": int(len(f)), "positive_rate": round(float(f.label.mean()), 5)}
    boosters = {}
    for name, feats in {"fanin_only": ["senders"], "serving": SERVING, "offline": OFFLINE}.items():
        b = fit(f, feats, tr, va)
        boosters[name] = b
        res[f"pr_auc_{name}"] = round(float(average_precision_score(y, b.predict(f.loc[te, feats].values))), 4)
    res["pr_auc_base_rate"] = round(float(y.mean()), 5)
    out.mkdir(parents=True, exist_ok=True)
    boosters["serving"].save_model(str(out / "model.txt"))
    (out / "meta.json").write_text(json.dumps({"features": SERVING, "monotone": [MONOTONE[c] for c in SERVING],
                                               "metrics_holdout_accounts": res}, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    print(json.dumps(train_all(pd.read_parquet(DAYS)), indent=1))
