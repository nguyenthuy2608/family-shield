"""IBM AMLworld HI-Small -> empirical fan-in of receiving accounts (unique senders per day).

Only aggregate distributions leave this module; they are committed as data/aml_fanin.json.
Account age is not derivable (the dataset spans ~18 days), so it stays synthetic (DATA_CARD).
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd

FANIN_PATH = Path(__file__).resolve().parent / "aml_fanin.json"
CAP = 50


def _dist(counts: pd.Series) -> dict[int, float]:
    p = counts.clip(upper=CAP).value_counts(normalize=True).sort_index()
    return {int(k): round(float(v), 6) for k, v in p.items()}


def recipient_profiles(d: str | Path | None = None) -> dict[str, dict[int, float]]:
    d = Path(d or os.environ["IBM_AML_DIR"])
    t = pd.read_csv(d / "HI-Small_Trans.csv", usecols=[0, 1, 2, 3, 4, 10], header=0,
                    names=["ts", "from_bank", "from_acc", "to_bank", "to_acc", "laundering"],
                    dtype=str)
    t["day"] = t.ts.str[:10]
    t["sender"] = t.from_bank + ":" + t.from_acc
    t["receiver"] = t.to_bank + ":" + t.to_acc
    t = t[t.sender != t.receiver]
    t["laundering"] = t.laundering == "1"
    per_day = t.groupby(["receiver", "day"]).agg(senders=("sender", "nunique"), laundering=("laundering", "any"))
    dirty = set(t.loc[t.laundering, "receiver"])
    is_dirty = per_day.index.get_level_values("receiver").isin(dirty)
    return {"clean": _dist(per_day.senders[~is_dirty]), "laundering": _dist(per_day.senders[per_day.laundering])}


def load_profiles(path: Path = FANIN_PATH) -> dict[str, dict[int, float]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {g: {int(k): v for k, v in dist.items()} for g, dist in raw.items()}


if __name__ == "__main__":
    prof = recipient_profiles(sys.argv[1] if len(sys.argv) > 1 else None)
    FANIN_PATH.write_text(json.dumps(prof, indent=1), encoding="utf-8")
    print({g: len(v) for g, v in prof.items()})
