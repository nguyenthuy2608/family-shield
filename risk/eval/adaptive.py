"""Part E.2: recall when the fraudster adapts — (a) hangs up before the transfer, (b) splits each transfer into 3,
(c) uses an old, quiet recipient account, (d) a + c. Variants are rebuilt at request level, then re-featurised."""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

from app.model import RiskModel
from eval.diagnose import SCAM
from eval.harness import HIGH, adaptive_variants, case_bank_eval, score_rows
from train.train import featurize

OLD_ACCOUNT = dict(recipient_account_age_days=2000, recipient_unique_senders_24h=1, recipient_report_count=0,
                   recipient_flagged=False, recipient_unique_receivers_24h=0, recipient_passthrough_ratio=0.0)


def _hang_up(r: dict) -> list[dict]:
    return [{**r, "on_call": False}]


def _old_account(r: dict) -> list[dict]:
    return [{**r, **OLD_ACCOUNT}]


def _split(r: dict, parts: int = 3, gap_min: int = 5) -> list[dict]:
    at = r["at"] if isinstance(r["at"], datetime) else pd.Timestamp(r["at"]).to_pydatetime()
    each = max(int(r["amount"] / parts), 1000)
    out, prior = [], list(r.get("recent_to_recipient", []))
    for k in range(parts):
        t = at + timedelta(minutes=gap_min * k)
        out.append({**r, "at": t, "amount": each, "balance": max(int(r["balance"] - each * k), 0),
                    "recent_to_recipient": list(prior)})
        prior.append({"amount": each, "at": t, "direction": "out"})
    return out


VARIANTS = {"original": lambda r: [r], "hang_up": _hang_up, "split_3": _split, "old_account": _old_account,
            "hang_up+old_account": lambda r: _old_account(_hang_up(r)[0])}


def adaptive_table(model: RiskModel, scored_rows: pd.DataFrame, cases: list[dict] | None = None) -> dict:
    """scored_rows: generated rows (with request) of the evaluation users; recall = share of scam sessions with
    any transfer >= HIGH after the change."""
    scam = scored_rows[scored_rows.scenario.isin(SCAM)]
    out = {}
    for name, fn in VARIANTS.items():
        rows = [dict(base, request=req) for base in scam.to_dict("records") for req in fn(base["request"])]
        df = pd.DataFrame(rows)
        s = score_rows(model, featurize(df), df)
        out[name] = round(float(s.assign(hi=s.level.isin(HIGH)).groupby("session_id").hi.any().mean()), 4)
    if cases:
        hung = [adaptive_variants(c)[0] for c in cases]
        old = [adaptive_variants(c)[1] for c in cases]
        both = [adaptive_variants(h)[1] for h in hung]
        out["case_bank"] = {k: round(case_bank_eval(model, v)[0], 4)
                            for k, v in (("original", cases), ("hang_up", hung), ("old_account", old),
                                         ("hang_up+old_account", both))}
    return out
