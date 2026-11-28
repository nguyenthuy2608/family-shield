"""Berka (PKDD'99, real anonymised Czech bank) -> per-account outgoing-transfer timelines in VND."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

TARGET_MEDIAN_VND = 500_000
STAT_COLUMNS = ["tx_count_7d", "tx_count_30d", "amount_p90_90d", "max_amount_90d", "days_since_last_out",
                "new_recipients_30d", "median_90d"]
COLUMNS = ["account_id", "date", "amount", "balance_before", "recipient", "is_new_recipient",
           "first_seen_days", "user_median", "age_group", "is_org", *STAT_COLUMNS]
# payee types that are organisations (household bills, insurance, loan repayment, leasing)
ORG_KSYMBOLS = {"SIPO", "POJISTNE", "UVER", "LEASING"}


def user_history_stats(out: pd.DataFrame) -> pd.DataFrame:
    """Per transfer, stats of the same account's EARLIER transfers only (rows sorted by account, date, order).
    Windows are inclusive of the boundary day (t - 30d <= date_j < row i)."""
    out = out.sort_values(["account_id", "date"], kind="stable")
    cols = {c: np.full(len(out), np.nan) for c in STAT_COLUMNS}
    pos = 0
    for _, g in out.groupby("account_id", sort=False):
        d = g.date.values.astype("datetime64[D]").astype(np.int64)
        a = g.amount.values.astype(float)
        new = g.is_new_recipient.values.astype(bool)
        for i in range(len(g)):
            j7, j30, j90 = (np.searchsorted(d[:i], d[i] - w, side="left") for w in (7, 30, 90))
            cols["tx_count_7d"][pos + i] = i - j7
            cols["tx_count_30d"][pos + i] = i - j30
            cols["new_recipients_30d"][pos + i] = new[j30:i].sum()
            if i > j90:
                cols["amount_p90_90d"][pos + i] = np.quantile(a[j90:i], 0.9)
                cols["max_amount_90d"][pos + i] = a[j90:i].max()
                cols["median_90d"][pos + i] = np.median(a[j90:i])
            if i:
                cols["days_since_last_out"][pos + i] = d[i] - d[i - 1]
        pos += len(g)
    return out.assign(**cols)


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
    out["is_org"] = out.k_symbol.fillna("").str.strip().isin(ORG_KSYMBOLS)
    # novelty and first contact over the full history, before cutting the window
    out["is_new_recipient"] = ~out.duplicated(["account_id", "recipient"])
    first = out.groupby(["account_id", "recipient"]).date.transform("min")
    out["first_seen_days"] = (out.date - first).dt.days.astype(float)
    out["balance_before"] = out.balance + out.amount  # Berka balance is after the transaction

    anchor = out.date.max()
    in_window = out.date >= anchor - pd.Timedelta(days=days)
    k = TARGET_MEDIAN_VND / out[in_window].amount.median()
    out["amount"] = out.amount * k
    out["balance_before"] = out.balance_before * k
    out = user_history_stats(out)  # over the full history, so stats at the window start see earlier months
    out = out[out.date >= anchor - pd.Timedelta(days=days)].copy()
    out["user_median"] = out.median_90d.fillna(TARGET_MEDIAN_VND)  # history only (no look-ahead)

    birth = _owner_birth_year(d)
    age = anchor.year - out.account_id.map(birth).fillna(anchor.year - 40).astype(int)
    out["age_group"] = age.map(_age_group)
    out.attrs["k"] = k
    return out[COLUMNS].reset_index(drop=True)
