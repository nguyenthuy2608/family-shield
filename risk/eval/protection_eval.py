"""Task 16 eval on holdout Berka users: default settings vs personalised (time split: first 2/3 of each user's history
to suggest, last 1/3 to count false alerts; recall on fresh injected scam sessions with another seed).

python -m eval.protection_eval -> reports/protection_eval.json
"""
import json

import numpy as np
import pandas as pd

from app import protection, scorer
from app.model import RiskModel
from eval.harness import REPORTS, _freeze_holdout

ORDER = protection.ORDER


def _fa(levels, amounts, lv, amt, months):
    return sum(ORDER[l] >= ORDER[lv] and a >= amt for l, a in zip(levels, amounts)) / months


def main(max_users: int = 300) -> dict:
    from train.train import build_dataset
    scorer.set_model(RiskModel.load())
    df = build_dataset()
    hold = _freeze_holdout(df)
    normal = df[(df.scenario == "normal") & df.user_id.isin(hold)].sort_values("at")
    rows = []
    for uid, g in list(normal.groupby("user_id"))[:max_users]:
        if len(g) < 9:
            continue
        reqs = [json.loads(json.dumps(r, default=str)) for r in g.request]
        cut = int(len(reqs) * 2 / 3)
        age = g.age_group.iloc[0]
        median = float(np.median([r["amount"] for r in reqs[:cut]]))
        s = protection.suggest({"age_group": age}, {"median_amount": median}, reqs[:cut])
        later = reqs[cut:]
        months = protection._months(later)
        lv_am = [protection._level(r) for r in later]
        levels, amounts = [x[0] for x in lv_am], [x[1] for x in lv_am]
        balance = float(np.median([r["balance"] for r in reqs]))
        probes = [[protection._level(r) for r in sess] for sess in protection._sessions(age, median, balance, n=8, seed=7)]

        def rec(lv, amt):
            return float(np.mean([any(ORDER[l] >= ORDER[lv] and a >= amt for l, a in p) for p in probes]))
        default_lv = protection.BASE[age]["auto_notify_level"]
        rows.append({"user": uid, "age": age, "default_fa": _fa(levels, amounts, default_lv, 0, months),
                     "personal_fa": _fa(levels, amounts, s["auto_notify_level"], s["notify_min_amount"], months),
                     "default_recall": rec(default_lv, 0), "personal_recall": rec(s["auto_notify_level"], s["notify_min_amount"]),
                     "level": s["auto_notify_level"], "min_amount": s["notify_min_amount"]})
    r = pd.DataFrame(rows)
    out = {"users": int(len(r)),
           "default": {"false_alerts_per_month": round(r.default_fa.mean(), 3), "recall_injected": round(r.default_recall.mean(), 3)},
           "personalised": {"false_alerts_per_month": round(r.personal_fa.mean(), 3), "recall_injected": round(r.personal_recall.mean(), 3)},
           "share_users_over_1_false_per_month": {"default": round(float((r.default_fa > 1).mean()), 3),
                                                   "personalised": round(float((r.personal_fa > 1).mean()), 3)},
           "chosen_level": r.level.value_counts(normalize=True).round(3).to_dict(),
           "median_min_amount": int(r.min_amount.median())}
    (REPORTS / "protection_eval.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(main(), indent=1))
