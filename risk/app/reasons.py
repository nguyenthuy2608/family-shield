"""Reason codes from per-feature contributions, and hard floors (spec §7)."""
from collections import defaultdict

FEATURE_TO_CODE = {
    "amount_to_balance": "HIGH_AMOUNT_RATIO", "cum_out_to_balance": "HIGH_AMOUNT_RATIO",
    "log_amount": "UNUSUAL_AMOUNT", "amount_vs_user_median": "UNUSUAL_AMOUNT",
    "is_new_recipient": "NEW_RECIPIENT", "pasted_account": "NEW_RECIPIENT",
    "recipient_flagged": "FLAGGED_RECIPIENT", "hour": "LATE_NIGHT",
    "chain_len": "ESCALATING_CHAIN", "growth_ratio": "ESCALATING_CHAIN", "monotonic_frac": "ESCALATING_CHAIN",
    "inbound_bait": "ESCALATING_CHAIN", "rapid_debits": "ESCALATING_CHAIN",
    "topup_then_out": "TOPUP_THEN_OUT", "recipient_account_age_days": "NEW_RECIPIENT_ACCOUNT",
    "recipient_unique_senders_24h": "MULE_PATTERN", "recipient_report_count": "REPORTED_RECIPIENT",
    "on_call": "ON_CALL_DURING_TRANSFER", "remote_access_app": "REMOTE_ACCESS_ACTIVE", "new_device": "NEW_DEVICE",
    "family_alert_24h": "FAMILY_ALERT", "coached": "COACHING_SIGNS", "secrecy_requested": "COACHING_SIGNS",
    "urgency_pressure": "COACHING_SIGNS", "note_risky_keyword": "COACHING_SIGNS",
    "amount_vs_user_p90": "UNUSUAL_AMOUNT", "amount_vs_user_max": "UNUSUAL_AMOUNT", "dormant_then_large": "UNUSUAL_AMOUNT",
    "hour_outside_user_pattern": "LATE_NIGHT", "recipient_risk": "MULE_PATTERN",
}

# A code is stated only when its real-world condition holds.
TRIGGERS = {
    "ON_CALL_DURING_TRANSFER": lambda f: f["on_call"] > 0,
    "REMOTE_ACCESS_ACTIVE": lambda f: f["remote_access_app"] > 0,
    "NEW_RECIPIENT": lambda f: f["is_new_recipient"] > 0 or f["pasted_account"] > 0,
    "HIGH_AMOUNT_RATIO": lambda f: f["amount_to_balance"] >= 0.5 or f["cum_out_to_balance"] >= 0.5,
    # chain with the same recipient: escalating, rapid, or money received from them first (task-scam "commission")
    "ESCALATING_CHAIN": lambda f: (f["chain_len"] >= 3 and f["growth_ratio"] >= 2) or f["rapid_debits"] >= 3
    or f["inbound_bait"] > 0,
    "FLAGGED_RECIPIENT": lambda f: f["recipient_flagged"] > 0,
    "TOPUP_THEN_OUT": lambda f: f["topup_then_out"] > 0,
    "FAMILY_ALERT": lambda f: f["family_alert_24h"] > 0,
    "LATE_NIGHT": lambda f: f["hour"] >= 22 or f["hour"] < 5,
    "UNUSUAL_AMOUNT": lambda f: f["amount_vs_user_median"] >= 5 or f["amount_vs_user_max"] >= 2
    or f["dormant_then_large"] > 0,
    "COACHING_SIGNS": lambda f: max(f["coached"], f["secrecy_requested"], f["urgency_pressure"], f["note_risky_keyword"]) > 0,
    "NEW_RECIPIENT_ACCOUNT": lambda f: f["recipient_account_age_days"] < 30,
    "MULE_PATTERN": lambda f: f["recipient_unique_senders_24h"] >= 5,
    "REPORTED_RECIPIENT": lambda f: f["recipient_report_count"] >= 1,
    "NEW_DEVICE": lambda f: f["new_device"] > 0,
}

MAX_CODES = 3


def code_contributions(contrib: dict[str, float], f: dict[str, float]) -> dict[str, float]:
    per_code: dict[str, float] = defaultdict(float)
    for feature, value in contrib.items():
        if value > 0 and feature in FEATURE_TO_CODE:
            per_code[FEATURE_TO_CODE[feature]] += value
    return {c: v for c, v in per_code.items() if TRIGGERS[c](f)}


MIN_CODE_SHARE = 0.10  # a code must carry >= 10% of the positive contribution to be stated (the top one always is)


def top_reasons(contrib: dict[str, float], f: dict[str, float], k: int = MAX_CODES) -> list[str]:
    per_code = code_contributions(contrib, f)
    ranked = sorted(per_code, key=per_code.get, reverse=True)
    total = sum(per_code.values())
    return [c for i, c in enumerate(ranked[:k]) if i == 0 or per_code[c] >= MIN_CODE_SHARE * total]


def apply_floors(f: dict[str, float], score: int, codes: list[str]) -> tuple[int, list[str]]:
    # "≥ 1 other reason code" = another code whose condition holds, not one that survived the display filter:
    # otherwise a stronger coaching answer could crowd the others out and remove the floor (final review #1)
    others = [c for c, cond in TRIGGERS.items() if c != "COACHING_SIGNS" and cond(f)]
    floors = [
        (f["recipient_flagged"] > 0, 80, "FLAGGED_RECIPIENT"),
        # secrecy ("dặn không được kể với người nhà") counts like coached: the model gives it ~0 gain (final review #3)
        ((f["coached"] > 0 or f["secrecy_requested"] > 0) and bool(others), 80, "COACHING_SIGNS"),
        (f["recipient_report_count"] >= 3, 60, "REPORTED_RECIPIENT"),
        # a wallet-registered organisation (new shop, school) is not a mule: dev N6 false CRITICALs (30/11)
        (f["recipient_account_age_days"] < 7 and f["recipient_unique_senders_24h"] >= 5
         and f["recipient_is_registered_org"] == 0, 80, "MULE_PATTERN"),
    ]
    floor_codes = []
    for hit, floor, code in floors:
        if hit:
            score = max(score, floor)
            floor_codes.append(code)
    merged = floor_codes + [c for c in codes if c not in floor_codes]
    return score, merged[:MAX_CODES]
