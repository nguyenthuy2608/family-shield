"""Single source of truth: raw ScoreRequest -> feature vector (train and serve)."""
import math
from datetime import timedelta
from functools import lru_cache
from pathlib import Path

from app.schemas import ScoreRequest

FEATURE_NAMES = [
    # transaction
    "amount_to_balance", "log_amount", "amount_vs_user_median", "is_new_recipient", "recipient_flagged", "hour",
    # chain (user, recipient) in the last 24h
    "chain_len", "growth_ratio", "monotonic_frac", "cum_out_to_balance", "inbound_bait", "rapid_debits", "topup_then_out",
    # recipient aggregates
    "recipient_account_age_days", "recipient_unique_senders_24h", "recipient_report_count", "recipient_is_registered_org",
    "recipient_risk",
    # device (simulated in the demo)
    "on_call", "remote_access_app", "pasted_account", "new_device",
    # family, coaching, note
    "family_alert_24h", "coached", "secrecy_requested", "urgency_pressure", "note_risky_keyword",
    # user behaviour vs own history (Task 3d)
    "amount_vs_user_p90", "amount_vs_user_max", "hour_outside_user_pattern", "velocity_7d_vs_30d",
    "new_recipient_rate_30d", "dormant_then_large",
]

# Scenario model only (not the risk score): who is targeted and when. B3 (fake police vs students) and A1 share the
# same transfer signals; B2 peaks in Aug–Sep. Who the victim says is asking separates scenarios with the same
# transfer pattern (A3/X1 vs A1, B4). Unknown -> NaN (LightGBM missing branch).
SCENARIO_CONTEXT = ["user_age_group", "month", "caller_identity"]
AGE_CODE = {"18-22": 0.0, "23-44": 1.0, "45+": 2.0}
IDENTITY_CODE = {"other": 0.0, "authority": 1.0, "relative_news": 2.0, "acquaintance": 3.0, "job_invest": 4.0}


def scenario_context(age_group: str | None, at, caller_identity: str | None = None) -> list[float]:
    return [AGE_CODE.get(age_group, float("nan")), float(at.month), IDENTITY_CODE.get(caller_identity, float("nan"))]


_INCREASING = {
    "amount_to_balance", "log_amount", "amount_vs_user_median", "is_new_recipient", "recipient_flagged", "chain_len", "growth_ratio", "cum_out_to_balance", "rapid_debits",
    "topup_then_out", "recipient_unique_senders_24h", "recipient_report_count", "on_call", "remote_access_app",
    "new_device", "family_alert_24h", "coached", "secrecy_requested", "urgency_pressure", "note_risky_keyword",
    "amount_vs_user_p90", "amount_vs_user_max", "hour_outside_user_pattern", "dormant_then_large", "recipient_risk",
}
_DECREASING = {"recipient_account_age_days", "recipient_is_registered_org"}
MONOTONE = {n: (1 if n in _INCREASING else -1 if n in _DECREASING else 0) for n in FEATURE_NAMES}

WINDOW = timedelta(hours=24)
RAPID = timedelta(minutes=10)
DORMANT_DAYS = 30
# history unknown but median known -> impute p90/max from it (Berka: median p90/median = max/median = 1.16)
# shortcut: unknown history imputed from the median with a Berka ratio | upgrade: api/ always sends user_* from wallet history
P90_PER_MEDIAN = MAX_PER_MEDIAN = 1.16


RECIPIENT_MODEL = Path(__file__).resolve().parent.parent / "models" / "recipient_v1" / "model.txt"
RECIPIENT_BASE_RATE = 0.0027  # AMLworld positive rate; used when the recipient model is unavailable


@lru_cache(maxsize=1)
def _recipient_booster():
    try:
        import lightgbm as lgb
        return lgb.Booster(model_file=str(RECIPIENT_MODEL))
    except Exception:
        return None


@lru_cache(maxsize=4096)
def recipient_risk(senders: int, receivers: int, passthrough: float) -> float:
    """Task 18: P(recipient account is laundering money) from AMLworld-trained LightGBM (models/recipient_v1)."""
    b = _recipient_booster()
    if b is None:
        return RECIPIENT_BASE_RATE
    return float(b.predict([[senders, receivers, passthrough]])[0])


def _ratio(x: float, base: int | None) -> float:
    return min(x / base, 1000.0) if base else 1.0


def _outside(hour: int, usual: list[int] | None) -> float:
    if not usual:
        return 0.0
    lo, hi = usual
    inside = lo <= hour <= hi if lo <= hi else hour >= lo or hour <= hi  # window may wrap midnight
    return float(not inside)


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
        "recipient_report_count": float(max(req.recipient_report_count, int(req.recipient_under_review))),
        "recipient_is_registered_org": float(req.recipient_is_registered_org),
        "recipient_risk": recipient_risk(req.recipient_unique_senders_24h, req.recipient_unique_receivers_24h,
                                         round(req.recipient_passthrough_ratio, 1)),
        "on_call": float(req.on_call),
        "remote_access_app": float(req.remote_access_app),
        "pasted_account": float(req.pasted_account),
        "new_device": float(req.new_device),
        "family_alert_24h": float(req.family_alert_24h),
        "coached": float(req.coaching.coached),
        "secrecy_requested": float(req.coaching.secrecy_requested),
        "urgency_pressure": float(req.coaching.urgency_pressure),
        "note_risky_keyword": float(req.note_risky_keyword),
        "amount_vs_user_p90": _ratio(req.amount, req.user_amount_p90_90d or int(P90_PER_MEDIAN * req.user_median_amount)),
        "amount_vs_user_max": _ratio(req.amount, req.user_max_amount_90d or int(MAX_PER_MEDIAN * req.user_median_amount)),
        "hour_outside_user_pattern": _outside(req.at.hour, req.user_usual_hours),
        "velocity_7d_vs_30d": (req.user_tx_count_7d / 7) / (req.user_tx_count_30d / 30)
        if req.user_tx_count_30d and req.user_tx_count_7d is not None else 1.0,
        "new_recipient_rate_30d": req.user_new_recipients_30d / req.user_tx_count_30d
        if req.user_tx_count_30d and req.user_new_recipients_30d is not None else 0.0,
        "dormant_then_large": float(req.days_since_last_out is not None and req.days_since_last_out >= DORMANT_DAYS
                                    and req.amount >= (req.user_amount_p90_90d or 3 * max(req.user_median_amount, 1))),
    }
    return {n: f[n] for n in FEATURE_NAMES}
