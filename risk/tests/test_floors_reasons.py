from app.features import FEATURE_NAMES
from app.reasons import apply_floors, top_reasons
from app.scenarios import likely_scenario


def feats(**kw):
    f = {n: 0.0 for n in FEATURE_NAMES}
    f.update(recipient_account_age_days=365.0, hour=12.0, chain_len=1.0, growth_ratio=1.0, monotonic_frac=1.0)
    f.update(kw)
    return f


# --- floors ---
def test_floor_flagged_recipient():
    score, codes = apply_floors(feats(recipient_flagged=1), 10, [])
    assert score == 80 and codes[0] == "FLAGGED_RECIPIENT"


def test_floor_coached_with_other_code():
    score, codes = apply_floors(feats(coached=1, on_call=1), 65, ["ON_CALL_DURING_TRANSFER"])
    assert score == 80 and "COACHING_SIGNS" in codes


def test_coached_alone_no_floor():
    score, _ = apply_floors(feats(coached=1), 40, [])
    assert score == 40


def test_floor_reported_recipient():
    score, codes = apply_floors(feats(recipient_report_count=3), 20, [])
    assert score == 60 and "REPORTED_RECIPIENT" in codes


def test_floor_mule_pattern():
    score, codes = apply_floors(feats(recipient_account_age_days=3, recipient_unique_senders_24h=8), 50, [])
    assert score == 80 and codes[0] == "MULE_PATTERN"


def test_floor_never_lowers_score():
    score, _ = apply_floors(feats(recipient_report_count=3), 95, [])
    assert score == 95


def test_floor_codes_take_priority_and_max_three():
    codes_in = ["ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO", "NEW_RECIPIENT"]
    _, codes = apply_floors(feats(recipient_account_age_days=3, recipient_unique_senders_24h=8), 90, codes_in)
    assert codes == ["MULE_PATTERN", "ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO"]


# --- reasons ---
def test_reason_requires_trigger():
    codes = top_reasons({"on_call": 2.0, "is_new_recipient": 1.0}, feats(is_new_recipient=1))
    assert codes == ["NEW_RECIPIENT"]


def test_reasons_sorted_and_max_three():
    contrib = {"on_call": 3.0, "amount_to_balance": 2.0, "is_new_recipient": 1.0, "new_device": 0.5}
    f = feats(on_call=1, amount_to_balance=0.9, is_new_recipient=1, new_device=1)
    assert top_reasons(contrib, f) == ["ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO", "NEW_RECIPIENT"]


def test_negative_contributions_ignored():
    assert top_reasons({"on_call": -1.0}, feats(on_call=1)) == []


# --- likely scenario ---
def test_scenario_remote_access_is_a2():
    s = likely_scenario(["REMOTE_ACCESS_ACTIVE", "NEW_RECIPIENT"], feats(remote_access_app=1))
    assert (s.code, s.match) == ("A2", "high")


def test_scenario_family_alert_is_x1():
    assert likely_scenario(["FAMILY_ALERT"], feats(family_alert_24h=1)).code == "X1"


def test_scenario_chain_with_bait_is_b1_high():
    s = likely_scenario(["ESCALATING_CHAIN"], feats(inbound_bait=1, chain_len=3))
    assert (s.code, s.match) == ("B1", "high")


def test_scenario_chain_without_bait_is_b1_medium():
    assert likely_scenario(["ESCALATING_CHAIN"], feats(chain_len=3)).match == "medium"


def test_scenario_call_and_amount_is_a1():
    s = likely_scenario(["ON_CALL_DURING_TRANSFER", "HIGH_AMOUNT_RATIO"], feats(on_call=1))
    assert (s.code, s.match, s.name) == ("A1", "high", "Giả danh công an, viện kiểm sát")


def test_scenario_call_and_unusual_is_a3():
    assert likely_scenario(["ON_CALL_DURING_TRANSFER", "UNUSUAL_AMOUNT"], feats(on_call=1)).code == "A3"


def test_scenario_none():
    s = likely_scenario(["LATE_NIGHT"], feats(hour=23))
    assert (s.code, s.match) == (None, "none")


def test_inbound_bait_is_stated_as_chain():
    from app.reasons import TRIGGERS
    assert TRIGGERS["ESCALATING_CHAIN"](feats(inbound_bait=1.0))
    assert not TRIGGERS["ESCALATING_CHAIN"](feats())


def test_mule_floor_skips_registered_org():
    # a newly opened, wallet-registered shop with many buyers is not a mule (dev N6: 55% of false CRITICALs)
    f = feats(recipient_account_age_days=3, recipient_unique_senders_24h=8, recipient_is_registered_org=1)
    score, codes = apply_floors(f, 20, [])
    assert score == 20 and "MULE_PATTERN" not in codes
