import numpy as np
import pandas as pd
import pytest


def make_berka_like(n_accounts: int = 200, days: int = 120, seed: int = 0) -> pd.DataFrame:
    """Same columns as berka.load_timelines output, generated for tests."""
    rng = np.random.default_rng(seed)
    rows = []
    start = pd.Timestamp("1998-01-01")
    for acc in range(n_accounts):
        group = rng.choice(["45+", "23-44", "18-22"], p=[0.4, 0.4, 0.2])
        recipients = [f"AB:{acc}{k}" for k in range(3)]
        balance = float(rng.uniform(5e6, 60e6))
        seen = set()
        for d in sorted(rng.choice(days, size=int(rng.integers(5, 15)), replace=False)):
            r = recipients[int(rng.integers(0, 3))]
            amount = float(rng.lognormal(np.log(500_000), 0.6))
            rows.append(dict(account_id=acc, date=start + pd.Timedelta(days=int(d)), amount=amount,
                             balance_before=balance, recipient=r, is_new_recipient=r not in seen,
                             first_seen_days=0.0, user_median=500_000.0, age_group=group))
            seen.add(r)
    return pd.DataFrame(rows)


FANIN = {"clean": {1: 0.8, 2: 0.15, 3: 0.05}, "laundering": {1: 0.3, 2: 0.2, 5: 0.3, 12: 0.2}}


@pytest.fixture
def berka_like():
    return make_berka_like()


@pytest.fixture
def fanin():
    return FANIN
