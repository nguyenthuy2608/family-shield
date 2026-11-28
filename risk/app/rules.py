"""Rule baseline: fallback engine when the model is unavailable, and the H1 baseline."""

LEVELS = [(80, "CRITICAL"), (60, "HIGH"), (30, "MEDIUM"), (0, "LOW")]


def level_of(score: int) -> str:
    return next(name for floor, name in LEVELS if score >= floor)


# (feature, weight, condition)
RULES = [
    ("on_call", 35, lambda f: f["on_call"] > 0),
    ("remote_access_app", 40, lambda f: f["remote_access_app"] > 0),
    ("is_new_recipient", 20, lambda f: f["is_new_recipient"] > 0),
    ("amount_to_balance", 30, lambda f: f["amount_to_balance"] >= 0.8),
    ("hour", 10, lambda f: f["hour"] >= 22 or f["hour"] < 5),
    ("new_device", 15, lambda f: f["new_device"] > 0),
    ("recipient_report_count", 20, lambda f: f["recipient_report_count"] >= 1),
    ("recipient_account_age_days", 15, lambda f: f["recipient_account_age_days"] < 7),
    ("recipient_unique_senders_24h", 20, lambda f: f["recipient_unique_senders_24h"] >= 5),
    ("family_alert_24h", 25, lambda f: f["family_alert_24h"] > 0),
    ("growth_ratio", 35, lambda f: f["chain_len"] >= 3 and f["growth_ratio"] >= 3),
    ("inbound_bait", 10, lambda f: f["inbound_bait"] > 0),
    ("topup_then_out", 25, lambda f: f["topup_then_out"] > 0),
    ("amount_vs_user_median", 15, lambda f: f["amount_vs_user_median"] >= 10),
    ("coached", 30, lambda f: f["coached"] > 0),
    ("secrecy_requested", 20, lambda f: f["secrecy_requested"] > 0),
    ("urgency_pressure", 15, lambda f: f["urgency_pressure"] > 0),
    ("note_risky_keyword", 15, lambda f: f["note_risky_keyword"] > 0),
]


def rule_score(f: dict[str, float]) -> tuple[int, dict[str, float]]:
    contrib = {name: float(w) if cond(f) else 0.0 for name, w, cond in RULES}
    return min(100, int(sum(contrib.values()))), contrib
