"""Semi-real training data: real Berka transfers (label 0) + VN scam sessions injected into user timelines.

Noise rates and recipient profiles follow spec §8; every assumption is listed in DATA_CARD.md.
"""
import zlib
from datetime import timedelta
from functools import lru_cache

import numpy as np
import pandas as pd

from app.scenarios import load_scenarios
from data.berka import user_history_stats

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
NORMAL_NOISE = {"on_call": .01, "pasted_account": .02, "new_device": .01, "remote_access_app": .001,
                "family_alert_24h": .005, "note_risky_keyword": .005, "coached": .002,
                "secrecy_requested": .001, "urgency_pressure": .005, "topup": .15}
# account number pasted from a chat: common for any first transfer to someone (assumption, Task 3c)
PASTED_NEW_RECIPIENT = .30
# money received from the same counterparty in the previous 24h (friends paying back, splitting bills);
# Berka has no two-way counterparties at all, so this is an assumption (DATA_CARD)
TWO_WAY = {"known": .05, "new": .01}
# paying the same person in parts within a day; Berka has no same-day repeats (assumption, DATA_CARD)
SPLIT_PAYMENT = .05
RECURRING = {"N2", "N4"}  # monthly allowance, hụi
# recipient registered as an organisation (school, merchant) — assumption per hard negative (DATA_CARD)
ORG_P = {"N1": .9, "N4": .1, "N5": .5, "N6": .6}
HARD_NEG_RISKY = .3  # hard negatives carrying 1-2 risk signals, e.g. wedding gift at 22h (assumption)
HARD_NEG_SIGNALS = ["late_night", "on_call", "pasted_account", "new_device"]
# scam-session defaults when scenarios.yaml does not set p_*
SCAM_DEFAULT = {"p_on_call": .1, "p_remote": .02, "p_pasted": .5, "p_new_device": .15, "p_family_alert": .02,
                "p_topup": 0.0, "p_coached": .1, "p_secrecy": .1, "p_urgency": .15, "p_note": .1}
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


def _user_stats(row, usual_hours=None, extra_tx: int = 0, extra_max: float = 0.0, extra_new: int = 0) -> dict:
    """api/-side user history fields, from the Berka row's backward-looking stats (+ earlier steps of a session)."""
    def val(c):
        v = getattr(row, c, np.nan)
        return None if v is None or pd.isna(v) else v
    c7, c30, p90, mx, dsl, n30 = (val(c) for c in ("tx_count_7d", "tx_count_30d", "amount_p90_90d", "max_amount_90d",
                                                   "days_since_last_out", "new_recipients_30d"))
    mx = max(mx or 0.0, extra_max) or None
    return dict(user_tx_count_7d=None if c7 is None else int(c7) + extra_tx,
                user_tx_count_30d=None if c30 is None else int(c30) + extra_tx,
                user_amount_p90_90d=None if p90 is None else int(p90),
                user_max_amount_90d=None if mx is None else int(mx),
                user_usual_hours=usual_hours,
                days_since_last_out=None if dsl is None else (0 if extra_tx else int(dsl)),
                user_new_recipients_30d=None if n30 is None else int(n30) + extra_new)


def _usual_hours(hours: list[int]) -> list[int] | None:
    return [int(np.percentile(hours, 10)), int(np.percentile(hours, 90))] if len(hours) >= 5 else None


def _req(at, amount, balance, median, **kw) -> dict:
    r = dict(at=at.to_pydatetime() if hasattr(at, "to_pydatetime") else at, amount=int(max(amount, 1000)),
             balance=int(max(balance, 0)), user_median_amount=int(median))
    r.update(kw)
    r.setdefault("recent_to_recipient", [])
    r.setdefault("coaching", {"coached": 0, "secrecy_requested": 0, "urgency_pressure": 0})
    return r


# shortcut: receivers/pass-through sampled independently of senders | upgrade: sample the AML joint (senders, receivers, pass-through) together
def _flow(rng, group: str) -> dict:
    """Unique receivers + pass-through of a recipient, sampled from AMLworld (clean accounts / laundering days)."""
    j = _joint()
    if not j:
        return {}
    rows = j[group]
    k = int(rng.choice(len(rows), p=np.array([w for *_, w in rows]) / sum(w for *_, w in rows)))
    return dict(recipient_unique_receivers_24h=rows[k][1], recipient_passthrough_ratio=rows[k][2])


@lru_cache(maxsize=1)
def _joint():
    from data.aml import JOINT_PATH, load_joint
    return load_joint() if JOINT_PATH.exists() else None


def _clean_recipient(rng, fanin) -> dict:
    young = rng.random() < .02
    return dict(recipient_account_age_days=int(rng.uniform(0, 30) if young else rng.uniform(30, 3650)),
                recipient_unique_senders_24h=_sample_dist(rng, fanin["clean"]),
                recipient_report_count=int(rng.random() < .005), **_flow(rng, "clean"))


def _org_recipient(rng) -> dict:
    """Registered organisation: old account, many payers a day, never reported."""
    return dict(recipient_account_age_days=int(rng.uniform(365, 3650)), recipient_unique_senders_24h=int(rng.integers(5, 201)),
                recipient_report_count=0, recipient_is_registered_org=True)


def _mule_recipient(rng, fanin) -> dict:
    young = rng.random() < MULE["young_frac"]
    return dict(recipient_account_age_days=int(rng.uniform(0, 7) if young else rng.uniform(7, 3650)),  # rented/bought older accounts
                recipient_unique_senders_24h=_sample_dist(rng, fanin["laundering"]),
                recipient_report_count=int(rng.integers(1, 6)) if rng.random() < MULE["reported_frac"] else 0,
                recipient_flagged=bool(rng.random() < MULE["flagged_frac"]), **_flow(rng, "laundering"))


def _normal_rows(df: pd.DataFrame, fanin, rng) -> list[dict]:
    n = len(df)
    hours = rng.choice(24, size=n, p=HOUR_P)
    minutes = rng.integers(0, 60, size=n)
    noise = {k: rng.random(n) < p for k, p in NORMAL_NOISE.items()}
    topup_mult = rng.uniform(1.0, 1.5, size=n)
    pasted_new = rng.random(n) < PASTED_NEW_RECIPIENT
    two_way_u, two_way_mult = rng.random(n), rng.uniform(0.2, 2.0, size=n)
    two_way_min = rng.integers(5, 24 * 60, size=n)
    split_u, split_k = rng.random(n), rng.integers(1, 3, size=n)
    split_mult, split_min = rng.uniform(0.3, 1.5, size=(n, 2)), np.sort(rng.integers(5, 24 * 60, size=(n, 2)), axis=1)
    ats = df.date + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(minutes, unit="m")
    df = df.assign(at=ats.values)
    # same-day transfers keep Berka's order, so backward stats never count a later-in-the-day transfer
    df["at"] = df.groupby(["account_id", "date"]).at.transform(lambda x: np.sort(x.values))
    rec_profile: dict = {}
    history: dict = {}
    rows = []
    hours_seen: dict = {}
    for i, r in enumerate(df.sort_values(["account_id", "at"], kind="stable").itertuples()):
        key = (r.account_id, r.recipient)
        if key not in rec_profile:
            rec_profile[key] = _org_recipient(rng) if getattr(r, "is_org", False) else _clean_recipient(rng, fanin)
        prof = dict(rec_profile[key])
        if not prof.get("recipient_is_registered_org"):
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
                   on_call=bool(noise["on_call"][i]), pasted_account=bool(noise["pasted_account"][i] or (r.is_new_recipient and pasted_new[i])),
                   new_device=bool(noise["new_device"][i]), remote_access_app=bool(noise["remote_access_app"][i]),
                   family_alert_24h=bool(noise["family_alert_24h"][i]),
                   note_risky_keyword=bool(noise["note_risky_keyword"][i]),
                   topup_last_30m=int(r.amount * topup_mult[i]) if noise["topup"][i] else 0,
                   coaching={"coached": int(noise["coached"][i]), "secrecy_requested": int(noise["secrecy_requested"][i]),
                             "urgency_pressure": int(noise["urgency_pressure"][i])},
                   **_user_stats(r, _usual_hours(hours_seen.get(r.account_id, []))))
        hours_seen.setdefault(r.account_id, []).append(pd.Timestamp(r.at).hour)
        history.setdefault(key, []).append({"amount": req["amount"], "at": req["at"], "direction": "out"})
        rows.append(dict(user_id=str(r.account_id), session_id=f"n{i}", step=1, scenario="normal", label=0,
                         at=pd.Timestamp(r.at), age_group=r.age_group, variant="base", request=req, true_signals=[]))
    return rows


def _pick_anchor(rng, user_rows: pd.DataFrame, months=None) -> pd.Series:
    if months:
        m = user_rows[user_rows.date.dt.month.isin(months)]
        if len(m):
            user_rows = m
    return user_rows.iloc[int(rng.integers(0, len(user_rows)))]


DEVICE_P = {"on_call": "p_on_call", "remote_access_app": "p_remote", "pasted_account": "p_pasted",
            "new_device": "p_new_device", "family_alert_24h": "p_family_alert"}
AMOUNT_SIGNALS = {"amount_to_balance", "amount_vs_user_median", "cum_out_to_balance"}
P_HOUR_OVERLAP = .5  # share of scam sessions at the user's usual hours instead of the scenario's
P_AMOUNT_OVERLAP = .3  # share of scam sessions whose amounts look like the user's own transfers (assumption)
# coach "Ai đang yêu cầu bạn chuyển khoản này?": who the scammer claims to be, per scenario (scenarios.yaml)
CALLER_IDENTITY = {"A1": "authority", "A2": "authority", "B3": "authority", "A3": "relative_news", "X1": "relative_news",
                   "B4": "acquaintance", "A4": "job_invest", "B1": "job_invest", "B2": "job_invest"}
P_IDENTITY_TRUTHFUL = .5  # assumption: half of victims name who is asking, the rest pick "other" (told to hide it)


def caller_identity(code: str, sid: str) -> str:
    """Own RNG per session (stable crc32), so the main stream and the risk model's data stay byte-identical."""
    rng = np.random.default_rng(zlib.crc32(f"who:{sid}".encode()))
    return CALLER_IDENTITY[code] if rng.random() < P_IDENTITY_TRUTHFUL else "other"


def _signal_plan(rng, p) -> dict[str, bool]:
    """Each expected signal of the scenario is on with its own probability (addendum-hardening §1)."""
    return {sig: bool(rng.random() < pr) for sig, pr in p.get("p_signals", {}).items()}


def _injected(on: dict, req: dict, new_recipient: bool, amount_off: bool, scenario_hour: bool, step: int) -> list[str]:
    """What the generator deliberately put into this scam transfer (ground truth for reason-code quality)."""
    sig = [k for k, v in on.items() if v]
    sig += [k for k in ("on_call", "remote_access_app", "pasted_account", "new_device", "family_alert_24h",
                        "note_risky_keyword") if req.get(k)]
    sig += [k for k, v in req["coaching"].items() if v and k != "caller_identity"]  # identity is not a risk signal
    if new_recipient:
        sig += ["recipient"] + (["is_new_recipient"] if step == 0 else [])
    if not amount_off:
        sig.append("amount")
    if req["topup_last_30m"] > 0:
        sig.append("topup")
    if req["recent_to_recipient"]:
        sig.append("chain")
    if scenario_hour:
        sig.append("hour")
    return sorted(set(sig))


def _scam_session(rng, code, params, anchor, user_id, age_group, fanin, sid, overrides=None,
                  usual_hours=None) -> list[dict]:
    p = {**SCAM_DEFAULT, **params, **(overrides or {})}
    on = _signal_plan(rng, p)
    use = lambda sig, default=True: on.get(sig, default)  # noqa: E731  (signal not expected -> scenario default)
    scenario_hour = "hours" in p and rng.random() >= p.get("p_hour_overlap", P_HOUR_OVERLAP)
    if scenario_hour:
        hour = int(rng.integers(p["hours"][0], p["hours"][1] + 1))
    else:
        hour = int(rng.choice(24, p=HOUR_P))
    t = anchor.date + timedelta(hours=hour, minutes=int(rng.integers(0, 60)))
    balance = float(anchor.balance_before)
    median = float(anchor.user_median)
    steps = int(rng.integers(p["steps"][0], p["steps"][1] + 1))
    new_recipient = not p.get("known_recipient", False) and use("is_new_recipient")
    recipient = p.get("recipient") or (_mule_recipient(rng, fanin) if new_recipient else _clean_recipient(rng, fanin))
    device = {sig: bool(rng.random() < p[key]) if sig not in on else on[sig] for sig, key in DEVICE_P.items()}
    coach_at = int(rng.integers(1, steps + 1))  # coaching answers appear from this step on
    coaching = {"coached": int(rng.random() < p["p_coached"]), "secrecy_requested": int(rng.random() < p["p_secrecy"]),
                "urgency_pressure": int(rng.random() < p["p_urgency"]), "caller_identity": caller_identity(code, sid)}
    note = bool(rng.random() < p["p_note"])
    # an amount signal switched off -> the transfer looks like this user's normal amounts
    amount_off = any(sig in on and not on[sig] for sig in AMOUNT_SIGNALS) or \
        rng.random() < p.get("p_amount_overlap", P_AMOUNT_OVERLAP)
    gap = p.get("gap_minutes", [5, 30])
    if "rapid_debits" in on and not on["rapid_debits"]:
        gap = [11, 60]
    if "chain_len" in on and not on["chain_len"]:
        gap = [25 * 60, 72 * 60]  # spread over days: the 24h chain window sees single steps
    growth = p.get("growth")
    if "growth_ratio" in on and not on["growth_ratio"]:
        growth = [1.0, 1.2]

    events: list[dict] = []
    if "bait_vnd" in p and use("inbound_bait"):  # inbound "profit"/"commission" before the first transfer
        bait = _uniform(rng, p["bait_vnd"])
        events.append({"amount": int(bait), "at": t - timedelta(minutes=int(rng.integers(10, 120))), "direction": "in"})
        balance += bait

    amounts: list[float] = []
    for s in range(steps):
        if p.get("amounts"):
            amount = p["amounts"][s]
        elif amount_off:
            amount = min(median * float(rng.lognormal(0, 0.5)), 0.45 * balance) if s == 0 else amounts[-1] * _uniform(rng, growth or [1.0, 1.2])
        elif "amount_frac_balance" in p:
            amount = _uniform(rng, p["amount_frac_balance"]) * balance
        elif s == 0:
            amount = _log_uniform(rng, p["amount_vnd"])
        elif "jump" in p and use("growth_ratio"):
            amount = amounts[-1] * _uniform(rng, p["jump"])
        elif growth:
            amount = amounts[-1] * _uniform(rng, growth)
        else:
            amount = _log_uniform(rng, p["amount_vnd"])
        amount = float(min(max(amount, 1000), AMOUNT_CAP))
        topup = 0.0
        do_topup = s == 0 and (on["topup_then_out"] if "topup_then_out" in on else rng.random() < p["p_topup"])
        if do_topup:
            topup = balance * _uniform(rng, (0.5, 1.5))  # money moved in from savings minutes before
            balance += topup
            if "amount_frac_balance" in p and not amount_off:
                amount = _uniform(rng, p["amount_frac_balance"]) * balance
        if amount > balance:
            # victim tops up / borrows to cover it (always in escalating chains), else sends what is left
            if on.get("topup_then_out", True) and ("growth" in p or rng.random() < .5):
                extra = amount - balance + amount * _uniform(rng, (0, .1))
                topup += extra
                balance += extra
            else:
                amount = max(0.95 * balance, 1000)
        req = _req(t, amount, balance, median, is_new_recipient=new_recipient and s == 0, **recipient, **device,
                   topup_last_30m=int(topup), note_risky_keyword=note,
                   recent_to_recipient=[e for e in events if t - timedelta(hours=24) <= e["at"] <= t],
                   coaching=coaching if s + 1 >= coach_at else None,
                   **_user_stats(anchor, usual_hours, extra_tx=s, extra_max=max(amounts, default=0.0),
                                 extra_new=int(new_recipient and s > 0)))
        if req["coaching"] is None:
            req["coaching"] = {"coached": 0, "secrecy_requested": 0, "urgency_pressure": 0}
        amounts.append(amount)
        events.append({"amount": req["amount"], "at": t, "direction": "out"})
        balance = max(balance - amount, 0.0)
        yield dict(user_id=user_id, session_id=sid, step=s + 1, scenario=code, label=1, at=pd.Timestamp(t),
                   age_group=age_group, variant="base", request=req,
                   true_signals=_injected(on, req, new_recipient, amount_off, scenario_hour, s))
        if code == "B1" and s == 0 and use("inbound_bait"):  # commission paid back x1.1 after the first task
            back = amount * 1.1
            events.append({"amount": int(back), "at": t + timedelta(minutes=2), "direction": "in"})
            balance += back
        t = t + timedelta(minutes=int(rng.integers(gap[0], gap[1] + 1)))


def _hard_negative(rng, code, params, anchor, user_id, age_group, fanin, sid, usual_hours=None) -> dict:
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
    new_recipient = bool(params.get("new_recipient", False))
    if rng.random() < ORG_P.get(code, 0):
        rec["recipient_is_registered_org"] = True
    variant = "base"
    if code == "N1" and rng.random() < .3:  # school's new account for this term
        new_recipient, variant = True, "risky"
        rec.update(recipient_account_age_days=int(rng.uniform(0, 30)), recipient_unique_senders_24h=int(rng.integers(20, 201)))
    if rng.random() < HARD_NEG_RISKY:  # 1-2 risk signals on an innocent transfer (addendum-hardening §1)
        variant = "risky"
        for sig in rng.choice(HARD_NEG_SIGNALS, size=int(rng.integers(1, 3)), replace=False):
            if sig == "late_night":
                t = anchor.date + timedelta(hours=int(rng.integers(22, 24)), minutes=int(rng.integers(0, 60)))
            else:
                kw[str(sig)] = True
    stats = _user_stats(anchor, usual_hours)
    if code in RECURRING:  # paid every month: a similar amount is already in the 90-day history
        stats["user_max_amount_90d"] = max(stats["user_max_amount_90d"] or 0, int(amount * _uniform(rng, (1.0, 1.2))))
        stats["user_amount_p90_90d"] = max(stats["user_amount_p90_90d"] or 0, int(amount * _uniform(rng, (0.8, 1.0))))
    req = _req(t, amount, balance, anchor.user_median, is_new_recipient=new_recipient,
               topup_last_30m=int(topup), recent_to_recipient=recent, **rec, **kw, **stats)
    return dict(user_id=user_id, session_id=sid, step=1, scenario=code, label=0, at=pd.Timestamp(t),
                age_group=age_group, variant=variant, request=req, true_signals=[])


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
                                   dict(steps=[1, 1], amount_frac_balance=[0.9, 1.0], hours=[20, 22], p_hour_overlap=0, p_amount_overlap=0,
                                        p_signals=dict(on_call=1, topup_then_out=0, is_new_recipient=1, amount_to_balance=1),
                                        p_on_call=1.0,
                                        p_pasted=1.0, p_topup=0.0, recipient=rec, p_coached=0, p_secrecy=0,
                                        p_urgency=0, p_note=0, p_new_device=0, p_family_alert=0)))
        b1 = pd.Series(dict(date=day, balance_before=6_000_000 * _uniform(rng, (0.7, 1.3)),
                            user_median=300_000 * _uniform(rng, (0.7, 1.3))))
        j = _uniform(rng, (0.9, 1.1))
        rows += list(_scam_session(rng, "B1", scen["B1"], b1, f"demo2-{i}", "18-22", fanin, f"d2-{i}",
                                   dict(steps=[3, 3], amounts=[500_000 * j, 1_500_000 * j, 4_000_000 * j],
                                        bait_vnd=[45_000, 55_000], hours=[20, 22], gap_minutes=[10, 30], p_hour_overlap=0, p_amount_overlap=0,
                                        p_signals=dict(inbound_bait=1, chain_len=1, growth_ratio=1, cum_out_to_balance=1),
                                        p_on_call=0, p_pasted=0, p_coached=0, p_secrecy=0, p_urgency=0, p_note=0,
                                        p_new_device=0, p_family_alert=0)))
    return rows


def generate(berka_df: pd.DataFrame, fanin: dict, seed: int, demo_copies: int = 20,
             scam_user_frac: float = 0.015, hard_neg_frac: float = 0.03) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    scen = {s.code: s.params for s in load_scenarios()}
    if "tx_count_7d" not in berka_df:  # fixtures: derive the backward stats from the given rows
        berka_df = user_history_stats(berka_df)
    rows = _normal_rows(berka_df, fanin, rng)
    seen = {}
    for r in rows:
        seen.setdefault(r["user_id"], []).append((r["at"], r["at"].hour))

    def usual(acc, day):
        return _usual_hours([h for t, h in seen.get(str(acc), []) if t < day])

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
        rows += list(_scam_session(rng, code, scen[code], anchor, str(acc), age, fanin, f"s{i}",
                                   usual_hours=usual(acc, anchor.date)))

    n_neg = round(hard_neg_frac * len(berka_df))
    for i in range(n_neg):
        code = NEG[i % len(NEG)]
        acc = accounts[int(rng.integers(0, len(accounts)))]
        g = by_user[acc]
        anchor = _pick_anchor(rng, g, scen[code].get("months"))
        rows.append(_hard_negative(rng, code, scen[code], anchor, str(acc), g.age_group.iloc[0], fanin, f"h{i}",
                                   usual_hours=usual(acc, anchor.date)))

    rows += _demo_sessions(rng, demo_copies, fanin, scen)
    df = pd.DataFrame(rows)
    # api/ sends the sender's age group (scenario model only); keep the request the single source for train and serve
    df["request"] = [{**r, "user_age_group": a} for r, a in zip(df.request, df.age_group)]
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
