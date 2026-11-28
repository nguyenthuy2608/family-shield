"""Berka (PKDD'99, real anonymised Czech bank) -> per-account outgoing-transfer timelines in VND."""
import os
from pathlib import Path

import pandas as pd

TARGET_MEDIAN_VND = 500_000
COLUMNS = ["account_id", "date", "amount", "balance_before", "recipient", "is_new_recipient",
           "first_seen_days", "user_median", "age_group"]


def _age_group(age: int) -> str:
    return "45+" if age >= 45 else "23-44" if age >= 23 else "18-22"


def _owner_birth_year(d: Path) -> pd.Series:
    disp = pd.read_csv(d / "disp.asc", sep=";")
    client = pd.read_csv(d / "client.asc", sep=";", dtype={"birth_number": str})
    client["birth_year"] = 1900 + client.birth_number.str[:2].astype(int)  # YYMMDD, female month +50
    owners = disp[disp.type == "OWNER"].merge(client, on="client_id")
    return owners.set_index("account_id").birth_year


def load_timelines(d: str | Path | None = None, days: int = 90) -> pd.DataFrame:
    """Outgoing transfers in the last `days` days (anchored at the latest transfer), amounts scaled by one K."""
    d = Path(d or os.environ["BERKA_DIR"])
    t = pd.read_csv(d / "trans.asc", sep=";", dtype={"date": str, "bank": str, "account": str}, low_memory=False)
    t["date"] = pd.to_datetime(t.date, format="%y%m%d")
    out = t[(t.type == "VYDAJ") & (t.operation == "PREVOD NA UCET")].copy()
    out = out.sort_values(["account_id", "date", "trans_id"])
    out["recipient"] = out.bank.fillna("") + ":" + out.account.fillna("")
    # novelty and first contact over the full history, before cutting the window
    out["is_new_recipient"] = ~out.duplicated(["account_id", "recipient"])
    first = out.groupby(["account_id", "recipient"]).date.transform("min")
    out["first_seen_days"] = (out.date - first).dt.days.astype(float)
    out["balance_before"] = out.balance + out.amount  # Berka balance is after the transaction

    anchor = out.date.max()
    out = out[out.date >= anchor - pd.Timedelta(days=days)].copy()
    k = TARGET_MEDIAN_VND / out.amount.median()
    out["amount"] = out.amount * k
    out["balance_before"] = out.balance_before * k
    out["user_median"] = out.groupby("account_id").amount.transform("median")

    birth = _owner_birth_year(d)
    age = anchor.year - out.account_id.map(birth).fillna(anchor.year - 40).astype(int)
    out["age_group"] = age.map(_age_group)
    out.attrs["k"] = k
    return out[COLUMNS].reset_index(drop=True)
