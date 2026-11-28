"""Single source of truth: raw ScoreRequest -> feature vector (train and serve)."""
import math
from datetime import timedelta

from app.schemas import ScoreRequest

FEATURE_NAMES = [
    # transaction
    "amount_to_balance", "log_amount", "amount_vs_user_median", "is_new_recipient", "recipient_flagged", "hour",
    # chain (user, recipient) in the last 24h
    "chain_len", "growth_ratio", "monotonic_frac", "cum_out_to_balance", "inbound_bait", "rapid_debits", "topup_then_out",
    # recipient aggregates
    "recipient_account_age_days", "recipient_unique_senders_24h", "recipient_report_count",
    # device (simulated in the demo)
    "on_call", "remote_access_app", "pasted_account", "new_device",
    # family, coaching, note
    "family_alert_24h", "coached", "secrecy_requested", "urgency_pressure", "note_risky_keyword",
]

_INCREASING = {
    "amount_to_balance", "recipient_flagged", "chain_len", "growth_ratio", "cum_out_to_balance", "rapid_debits",
    "topup_then_out", "recipient_unique_senders_24h", "recipient_report_count", "on_call", "remote_access_app",
    "new_device", "family_alert_24h", "coached", "secrecy_requested", "urgency_pressure", "note_risky_keyword",
}
MONOTONE = {n: (1 if n in _INCREASING else -1 if n == "recipient_account_age_days" else 0) for n in FEATURE_NAMES}

WINDOW = timedelta(hours=24)
RAPID = timedelta(minutes=10)


def build_features(req: ScoreRequest) -> dict[str, float]:
    past = [t for t in req.recent_to_recipient if req.at - WINDOW <= t.at <= req.at]
    outs = sorted((t for t in past if t.direction == "out"), key=lambda t: t.at)
    out_amounts = [t.amount for t in outs]
    chain = out_amounts + [req.amount]
    steps = list(zip(chain, chain[1:]))
    sum_out = sum(out_amounts)

    f = {
        "amount_to_balance": min(req.amount / max(req.balance, 1), 1.0),
        "log_amount": math.log10(req.amount + 1),
        "amount_vs_user_median": req.amount / max(req.user_median_amount, 1) if req.user_median_amount else 1.0,
        "is_new_recipient": float(req.is_new_recipient),
        "recipient_flagged": float(req.recipient_flagged),
        "hour": float(req.at.hour),
        "chain_len": float(len(chain)),
        "growth_ratio": req.amount / min(out_amounts) if out_amounts and min(out_amounts) > 0 else 1.0,
        "monotonic_frac": sum(b > a for a, b in steps) / len(steps) if steps else 1.0,
        "cum_out_to_balance": min((sum_out + req.amount) / max(req.balance + sum_out, 1), 1.0),
        "inbound_bait": float(any(t.direction == "in" for t in past)),
        "rapid_debits": float(1 + sum(1 for t in outs if req.at - t.at <= RAPID)),
        "topup_then_out": float(req.topup_last_30m > 0 and req.amount >= 0.8 * req.topup_last_30m),
        "recipient_account_age_days": float(req.recipient_account_age_days),
        "recipient_unique_senders_24h": float(req.recipient_unique_senders_24h),
        "recipient_report_count": float(req.recipient_report_count),
        "on_call": float(req.on_call),
        "remote_access_app": float(req.remote_access_app),
        "pasted_account": float(req.pasted_account),
        "new_device": float(req.new_device),
        "family_alert_24h": float(req.family_alert_24h),
        "coached": float(req.coaching.coached),
        "secrecy_requested": float(req.coaching.secrecy_requested),
        "urgency_pressure": float(req.coaching.urgency_pressure),
        "note_risky_keyword": float(req.note_risky_keyword),
    }
    return {n: f[n] for n in FEATURE_NAMES}
