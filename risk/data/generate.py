"""Semi-real training data: real Berka transfers (label 0) + VN scam sessions injected into user timelines.

Noise rates and recipient profiles follow spec §8; every assumption is listed in DATA_CARD.md.
"""
from datetime import timedelta

import numpy as np
import pandas as pd

from app.scenarios import load_scenarios

SCAM = ["A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "X1"]
NEG = ["N1", "N2", "N3", "N4", "N5", "N6"]

# scenario mix per age group (Berka owners have no minors; 18-22 = young adults)
MIX = {
    "18-22": {"B1": .3, "B2": .2, "B3": .2, "B4": .1, "A4": .1, "A1": .05, "A3": .05},
    "23-44": {"A1": .15, "A2": .1, "A3": .1, "A4": .2, "B1": .2, "B2": .05, "B3": .05, "B4": .15},
    "45+": {"A1": .25, "A2": .2, "A3": .15, "A4": .1, "B4": .1, "X1": .2},
}
# normal activity by hour (Berka has dates only)
HOUR_W = np.array([1, .5, .3, .2, .2, .5, 2, 4, 6, 7, 7, 7, 8, 7, 6, 6, 6, 7, 8, 8, 7, 5, 3, 2], float)
HOUR_P = HOUR_W / HOUR_W.sum()

# noise on real normal transfers (spec §8 where given, else assumption)
NORMAL_NOISE = {"on_call": .01, "pasted_account": .03, "new_device": .01, "remote_access_app": .001,
                "family_alert_24h": .005, "note_risky_keyword": .005, "coached": .002,
                "secrecy_requested": .001, "urgency_pressure": .005, "topup": .02}
# money received from the same counterparty in the previous 24h (friends paying back, splitting bills);
# Berka has no two-way counterparties at all, so this is an assumption (DATA_CARD)
TWO_WAY = {"known": .05, "new": .01}
# paying the same person in parts within a day; Berka has no same-day repeats (assumption, DATA_CARD)
SPLIT_PAYMENT = .05
# scam-session defaults when scenarios.yaml does not set p_*
SCAM_DEFAULT = {"p_on_call": .1, "p_remote": .02, "p_pasted": .5, "p_new_device": .15, "p_family_alert": .02,
                "p_topup": 0.0, "p_coached": .25, "p_secrecy": .25, "p_urgency": .3, "p_note": .2}
MULE = {"young_frac": .6, "reported_frac": .3, "flagged_frac": .4}
LABEL_FLIP = {"scam": .02, "normal": .0002}
AMOUNT_CAP = 2_000_000_000


def _sample_dist(rng, dist: dict[int, float]) -> int:
    keys = np.array(list(dist))
    p = np.array(list(dist.values()), float)
    return int(rng.choice(keys, p=p / p.sum()))


def _uniform(rng, lo_hi) -> float:
    return float(rng.uniform(lo_hi[0], lo_hi[1]))


def _log_uniform(rng, lo_hi) -> float:
    return float(np.exp(rng.uniform(np.log(lo_hi[0]), np.log(lo_hi[1]))))


def _req(at, amount, balance, median, **kw) -> dict:
    r = dict(at=at.to_pydatetime() if hasattr(at, "to_pydatetime") else at, amount=int(max(amount, 1000)),
             balance=int(max(balance, 0)), user_median_amount=int(median))
    r.update(kw)
    r.setdefault("recent_to_recipient", [])
    r.setdefault("coaching", {"coached": 0, "secrecy_requested": 0, "urgency_pressure": 0})
    return r


def _clean_recipient(rng, fanin) -> dict:
    young = rng.random() < .02
    return dict(recipient_account_age_days=int(rng.uniform(0, 30) if young else rng.uniform(30, 3650)),
                recipient_unique_senders_24h=_sample_dist(rng, fanin["clean"]),
                recipient_report_count=int(rng.random() < .005))


def _mule_recipient(rng, fanin) -> dict:
    young = rng.random() < MULE["young_frac"]
    return dict(recipient_account_age_days=int(rng.uniform(0, 7) if young else rng.uniform(7, 3650)),  # rented/bought older accounts
                recipient_unique_senders_24h=_sample_dist(rng, fanin["laundering"]),
                recipient_report_count=int(rng.integers(1, 6)) if rng.random() < MULE["reported_frac"] else 0,
                recipient_flagged=bool(rng.random() < MULE["flagged_frac"]))


def _normal_rows(df: pd.DataFrame, fanin, rng) -> list[dict]:
    n = len(df)
    hours = rng.choice(24, size=n, p=HOUR_P)
    minutes = rng.integers(0, 60, size=n)
    noise = {k: rng.random(n) < p for k, p in NORMAL_NOISE.items()}
    topup_mult = rng.uniform(1.0, 1.5, size=n)
    two_way_u, two_way_mult = rng.random(n), rng.uniform(0.2, 2.0, size=n)
    two_way_min = rng.integers(5, 24 * 60, size=n)
    split_u, split_k = rng.random(n), rng.integers(1, 3, size=n)
    split_mult, split_min = rng.uniform(0.3, 1.5, size=(n, 2)), np.sort(rng.integers(5, 24 * 60, size=(n, 2)), axis=1)
    ats = df.date + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(minutes, unit="m")
    df = df.assign(at=ats.values)
    rec_profile: dict = {}
    history: dict = {}
    rows = []
    for i, r in enumerate(df.sort_values(["account_id", "at"]).itertuples()):
        key = (r.account_id, r.recipient)
        if key not in rec_profile:
            rec_profile[key] = _clean_recipient(rng, fanin)
        prof = dict(rec_profile[key])
        prof["recipient_unique_senders_24h"] = _sample_dist(rng, fanin["clean"])
        past = [t for t in history.get(key, []) if r.at - timedelta(hours=24) <= t["at"] < r.at]
        if split_u[i] < SPLIT_PAYMENT:
            past += [{"amount": int(r.amount * split_mult[i, j]), "at": (r.at - timedelta(minutes=int(split_min[i, j]))).to_pydatetime(),
                      "direction": "out"} for j in range(split_k[i])]
        if two_way_u[i] < TWO_WAY["new" if r.is_new_recipient else "known"]:
            past.append({"amount": int(r.amount * two_way_mult[i]), "at": (r.at - timedelta(minutes=int(two_way_min[i]))).to_pydatetime(),
                         "direction": "in"})
        req = _req(r.at, r.amount, r.balance_before, r.user_median, is_new_recipient=bool(r.is_new_recipient),
                   recent_to_recipient=past, **prof,
                   on_call=bool(noise["on_call"][i]), pasted_account=bool(noise["pasted_account"][i]),
                   new_device=bool(noise["new_device"][i]), remote_access_app=bool(noise["remote_access_app"][i]),
                   family_alert_24h=bool(noise["family_alert_24h"][i]),
                   note_risky_keyword=bool(noise["note_risky_keyword"][i]),
                   topup_last_30m=int(r.amount * topup_mult[i]) if noise["topup"][i] else 0,
                   coaching={"coached": int(noise["coached"][i]), "secrecy_requested": int(noise["secrecy_requested"][i]),
                             "urgency_pressure": int(noise["urgency_pressure"][i])})
        history.setdefault(key, []).append({"amount": req["amount"], "at": req["at"], "direction": "out"})
        rows.append(dict(user_id=str(r.account_id), session_id=f"n{i}", step=1, scenario="normal", label=0,
                         at=pd.Timestamp(r.at), age_group=r.age_group, request=req))
    return rows


def _pick_anchor(rng, user_rows: pd.DataFrame, months=None) -> pd.Series:
    if months:
        m = user_rows[user_rows.date.dt.month.isin(months)]
        if len(m):
            user_rows = m
    return user_rows.iloc[int(rng.integers(0, len(user_rows)))]


def _scam_session(rng, code, params, anchor, user_id, age_group, fanin, sid, overrides=None) -> list[dict]:
    p = {**SCAM_DEFAULT, **params, **(overrides or {})}
    hour = int(rng.integers(p["hours"][0], p["hours"][1] + 1)) if "hours" in p else int(rng.choice(24, p=HOUR_P))
    t = anchor.date + timedelta(hours=hour, minutes=int(rng.integers(0, 60)))
    balance = float(anchor.balance_before)
    median = float(anchor.user_median)
    steps = int(rng.integers(p["steps"][0], p["steps"][1] + 1))
    recipient = p.get("recipient") or _mule_recipient(rng, fanin)
    device = dict(on_call=bool(rng.random() < p["p_on_call"]), remote_access_app=bool(rng.random() < p["p_remote"]),
                  pasted_account=bool(rng.random() < p["p_pasted"]), new_device=bool(rng.random() < p["p_new_device"]),
                  family_alert_24h=bool(rng.random() < p["p_family_alert"]))
    coach_at = int(rng.integers(1, steps + 1))  # coaching answers appear from this step on
    coaching = {"coached": int(rng.random() < p["p_coached"]), "secrecy_requested": int(rng.random() < p["p_secrecy"]),
                "urgency_pressure": int(rng.random() < p["p_urgency"])}
    note = bool(rng.random() < p["p_note"])

    events: list[dict] = []
    if "bait_vnd" in p:  # inbound "profit"/"commission" before the first transfer
        bait = _uniform(rng, p["bait_vnd"])
        events.append({"amount": int(bait), "at": t - timedelta(minutes=int(rng.integers(10, 120))), "direction": "in"})
        balance += bait

    amounts: list[float] = []
    for s in range(steps):
        if p.get("amounts"):
            amount = p["amounts"][s]
        elif "amount_frac_balance" in p:
            amount = _uniform(rng, p["amount_frac_balance"]) * balance
        elif s == 0:
            amount = _log_uniform(rng, p["amount_vnd"])
        elif "jump" in p:
            amount = amounts[-1] * _uniform(rng, p["jump"])
        elif "growth" in p:
            amount = amounts[-1] * _uniform(rng, p["growth"])
        else:
            amount = _log_uniform(rng, p["amount_vnd"])
        amount = float(min(max(amount, 1000), AMOUNT_CAP))
        topup = 0.0
        if s == 0 and rng.random() < p["p_topup"]:  # money moved in from savings minutes before
            topup = balance * _uniform(rng, (0.5, 1.5))
            balance += topup
            if "amount_frac_balance" in p:
                amount = _uniform(rng, p["amount_frac_balance"]) * balance
        if amount > balance:  # victim tops up / borrows to cover the transfer
            extra = amount - balance + amount * _uniform(rng, (0, .1))
            topup += extra
            balance += extra
        req = _req(t, amount, balance, median, is_new_recipient=s == 0, **recipient, **device,  # known after step 1
                   topup_last_30m=int(topup), note_risky_keyword=note,
                   recent_to_recipient=[e for e in events if t - timedelta(hours=24) <= e["at"] <= t],
                   coaching=coaching if s + 1 >= coach_at else None)
        if req["coaching"] is None:
            req["coaching"] = {"coached": 0, "secrecy_requested": 0, "urgency_pressure": 0}
        amounts.append(amount)
        events.append({"amount": req["amount"], "at": t, "direction": "out"})
        balance -= amount
        yield dict(user_id=user_id, session_id=sid, step=s + 1, scenario=code, label=1, at=pd.Timestamp(t),
                   age_group=age_group, request=req)
        if code == "B1" and s == 0:  # commission paid back x1.1 after the first task
            back = amount * 1.1
            events.append({"amount": int(back), "at": t + timedelta(minutes=2), "direction": "in"})
            balance += back
        t = t + timedelta(minutes=int(rng.integers(p.get("gap_minutes", [5, 30])[0], p.get("gap_minutes", [5, 30])[1] + 1)))


def _hard_negative(rng, code, params, anchor, user_id, age_group, fanin, sid) -> dict:
    hour = int(rng.choice(24, p=HOUR_P))
    t = anchor.date + timedelta(hours=hour, minutes=int(rng.integers(0, 60)))
    amount = _log_uniform(rng, params["amount_vnd"])
    if code == "N3":
        amount = max(round(amount, -5), 100_000)
    balance = float(anchor.balance_before)
    topup = 0.0
    if amount > balance:
        topup = amount - balance + amount * _uniform(rng, (0, .1))
        balance += topup
    rec = _clean_recipient(rng, fanin)
    recent = []
    kw = {}
    if code == "N1":
        rec.update(recipient_account_age_days=int(rng.uniform(365, 3650)), recipient_unique_senders_24h=int(rng.integers(5, 41)))
    if code == "N2":
        kw["on_call"] = bool(rng.random() < .3)  # calling the child while sending to the child (spec §8.2)
    if code == "N4" and rng.random() < .3:
        recent = [{"amount": int(amount * _uniform(rng, (0.8, 1.2))), "at": t - timedelta(hours=int(rng.integers(1, 20))),
                   "direction": "in"}]
    if code == "N5":
        rec["recipient_unique_senders_24h"] = int(rng.integers(2, 21))
        kw["pasted_account"] = bool(rng.random() < .6)
    if code == "N6":
        rec.update(recipient_account_age_days=int(rng.uniform(1, 60)), recipient_unique_senders_24h=int(rng.integers(5, 31)),
                   recipient_report_count=0)
    req = _req(t, amount, balance, anchor.user_median, is_new_recipient=bool(params.get("new_recipient", False)),
               topup_last_30m=int(topup), recent_to_recipient=recent, **rec, **kw)
    return dict(user_id=user_id, session_id=sid, step=1, scenario=code, label=0, at=pd.Timestamp(t),
                age_group=age_group, request=req)


def _demo_sessions(rng, copies: int, fanin, scen) -> list[dict]:
    """Sessions shaped like the two demo scenes (spec §12), jittered."""
    rows = []
    base = pd.Timestamp("1998-06-01")
    for i in range(copies):
        day = base + timedelta(days=int(rng.integers(0, 180)))
        bal = 50_000_000 * _uniform(rng, (0.8, 1.2))
        a1 = pd.Series(dict(date=day, balance_before=bal, user_median=800_000 * _uniform(rng, (0.7, 1.3))))
        rec = dict(recipient_account_age_days=int(rng.integers(1, 6)), recipient_unique_senders_24h=int(rng.integers(6, 13)),
                   recipient_report_count=0, recipient_flagged=False)
        rows += list(_scam_session(rng, "A1", scen["A1"], a1, f"demo1-{i}", "45+", fanin, f"d1-{i}",
                                   dict(steps=[1, 1], amount_frac_balance=[0.9, 1.0], hours=[20, 22], p_on_call=1.0,
                                        p_pasted=1.0, p_topup=0.0, recipient=rec, p_coached=0, p_secrecy=0,
                                        p_urgency=0, p_note=0, p_new_device=0, p_family_alert=0)))
        b1 = pd.Series(dict(date=day, balance_before=6_000_000 * _uniform(rng, (0.7, 1.3)),
                            user_median=300_000 * _uniform(rng, (0.7, 1.3))))
        j = _uniform(rng, (0.9, 1.1))
        rows += list(_scam_session(rng, "B1", scen["B1"], b1, f"demo2-{i}", "18-22", fanin, f"d2-{i}",
                                   dict(steps=[3, 3], amounts=[500_000 * j, 1_500_000 * j, 4_000_000 * j],
                                        bait_vnd=[45_000, 55_000], hours=[20, 22], gap_minutes=[10, 30],
                                        p_on_call=0, p_pasted=0, p_coached=0, p_secrecy=0, p_urgency=0, p_note=0,
                                        p_new_device=0, p_family_alert=0)))
    return rows


def generate(berka_df: pd.DataFrame, fanin: dict, seed: int, demo_copies: int = 20,
             scam_user_frac: float = 0.015, hard_neg_frac: float = 0.03) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    scen = {s.code: s.params for s in load_scenarios()}
    rows = _normal_rows(berka_df, fanin, rng)

    by_user = {acc: g for acc, g in berka_df.groupby("account_id")}
    accounts = sorted(by_user)
    n_scam = max(len(SCAM), round(scam_user_frac * len(accounts)))
    scam_users = rng.choice(accounts, size=min(n_scam, len(accounts)), replace=False)
    for i, acc in enumerate(scam_users):
        g = by_user[acc]
        age = g.age_group.iloc[0]
        if i < len(SCAM):
            code = SCAM[i]  # every scenario present at least once
        else:
            mix = MIX[age]
            code = str(rng.choice(list(mix), p=np.array(list(mix.values())) / sum(mix.values())))
        anchor = _pick_anchor(rng, g, scen[code].get("months"))
        rows += list(_scam_session(rng, code, scen[code], anchor, str(acc), age, fanin, f"s{i}"))

    n_neg = round(hard_neg_frac * len(berka_df))
    for i in range(n_neg):
        code = NEG[i % len(NEG)]
        acc = accounts[int(rng.integers(0, len(accounts)))]
        g = by_user[acc]
        anchor = _pick_anchor(rng, g, scen[code].get("months"))
        rows.append(_hard_negative(rng, code, scen[code], anchor, str(acc), g.age_group.iloc[0], fanin, f"h{i}"))

    rows += _demo_sessions(rng, demo_copies, fanin, scen)
    df = pd.DataFrame(rows)
    flip = rng.random(len(df))
    scam = df.scenario.isin(SCAM)
    df.loc[scam & (flip < LABEL_FLIP["scam"]), "label"] = 0
    df.loc[(df.scenario == "normal") & (flip < LABEL_FLIP["normal"]), "label"] = 1
    return df.reset_index(drop=True)


def split_by_user(df: pd.DataFrame, seed: int, fracs=(0.7, 0.15, 0.15)):
    users = np.array(sorted(df.user_id.unique()))
    np.random.default_rng(seed).shuffle(users)
    a = int(fracs[0] * len(users))
    b = a + int(fracs[1] * len(users))
    parts = [set(users[:a]), set(users[a:b]), set(users[b:])]
    return tuple(df[df.user_id.isin(p)].reset_index(drop=True) for p in parts)
