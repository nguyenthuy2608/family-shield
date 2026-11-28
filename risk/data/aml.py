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


# ---------- Task 18: per (receiving account, day) behaviour for the recipient-risk model ----------
JOINT_PATH = Path(__file__).resolve().parent / "aml_recipient_joint.json"
PT_BINS = 10  # pass-through ratio quantised to 0.0, 0.1, ..., 1.0


def recipient_day_features(d: str | Path | None = None) -> pd.DataFrame:
    """One row per (account, day) that received money: unique senders, unique receivers it paid that day,
    pass-through (out/in amount that day, capped at 1), hours from first inbound to the next outbound,
    days since the account first appeared, and label = received laundering money that day.
    Amounts mix currencies (dataset has 15); ratios are within one account and day, mostly one currency."""
    d = Path(d or os.environ["IBM_AML_DIR"])
    t = pd.read_csv(d / "HI-Small_Trans.csv", usecols=[0, 1, 2, 3, 4, 5, 7, 10], header=0,
                    names=["ts", "fb", "fa", "tb", "ta", "recv", "paid", "laundering"],
                    dtype={"fb": str, "fa": str, "tb": str, "ta": str})
    t["ts"] = pd.to_datetime(t.ts, format="%Y/%m/%d %H:%M")
    t["day"] = t.ts.dt.floor("D")
    t["src"] = t.fb + ":" + t.fa
    t["dst"] = t.tb + ":" + t.ta
    t = t[t.src != t.dst]
    first_seen = pd.concat([t[["src", "ts"]].rename(columns={"src": "acc"}),
                            t[["dst", "ts"]].rename(columns={"dst": "acc"})]).groupby("acc").ts.min()
    inn = t.groupby(["dst", "day"]).agg(senders=("src", "nunique"), in_amt=("recv", "sum"), first_in=("ts", "min"),
                                        label=("laundering", "max"))
    out = t.groupby(["src", "day"]).agg(receivers=("dst", "nunique"), out_amt=("paid", "sum"), last_out=("ts", "max"))
    inn.index.names = out.index.names = ["acc", "day"]
    f = inn.join(out, how="left")
    f["receivers"] = f.receivers.fillna(0)
    f["passthrough"] = (f.out_amt.fillna(0) / f.in_amt.where(f.in_amt > 0)).clip(upper=1).fillna(0)
    f["hold_hours"] = ((f.last_out - f.first_in).dt.total_seconds() / 3600).where(f.last_out >= f.first_in)
    f = f.reset_index()
    f["age_days"] = (f.day - f.acc.map(first_seen).dt.floor("D")).dt.days
    return f[["acc", "day", "senders", "receivers", "passthrough", "hold_hours", "age_days", "label"]]


def joint_distribution(f: pd.DataFrame) -> dict:
    """Quantised joint (senders, receivers, pass-through) for clean accounts and laundering account-days."""
    dirty_acc = set(f.acc[f.label == 1])
    groups = {"clean": f[~f.acc.isin(dirty_acc)], "laundering": f[f.label == 1]}
    out = {}
    for g, x in groups.items():
        key = (x.senders.clip(upper=CAP).astype(int).astype(str) + "|" + x.receivers.clip(upper=CAP).astype(int).astype(str)
               + "|" + (x.passthrough * PT_BINS).round().astype(int).astype(str))
        out[g] = {k: round(float(v), 7) for k, v in key.value_counts(normalize=True).items()}
    return out


def load_joint(path: Path = JOINT_PATH) -> dict[str, list[tuple[int, int, float, float]]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {g: [(int(s), int(r), int(p) / PT_BINS, w) for k, w in d.items() for s, r, p in [k.split("|")]]
            for g, d in raw.items()}
