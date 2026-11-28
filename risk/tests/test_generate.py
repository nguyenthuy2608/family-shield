from pathlib import Path

import pandas as pd

from app.schemas import ScoreRequest
from data.berka import TARGET_MEDIAN_VND, load_timelines
from data.generate import generate, split_by_user

FRAUD = {"A1", "A2", "A3", "A4", "B1", "B2", "B3", "B4", "X1"}


def write_mini_berka(d: Path) -> None:
    (d / "trans.asc").write_text(
        '"trans_id";"account_id";"date";"type";"operation";"amount";"balance";"k_symbol";"bank";"account"\n'
        '1;1;981001;"PRIJEM";"VKLAD";50000.00;50000.00;"";;\n'
        '2;1;981002;"VYDAJ";"PREVOD NA UCET";1000.00;49000.00;"SIPO";"AB";111\n'
        '3;1;981101;"VYDAJ";"PREVOD NA UCET";3000.00;46000.00;"SIPO";"AB";111\n'
        '4;1;981201;"VYDAJ";"PREVOD NA UCET";2000.00;44000.00;"";"CD";222\n'
        '5;2;971201;"VYDAJ";"PREVOD NA UCET";9000.00;10000.00;"";"EF";333\n'
        '6;2;981215;"VYDAJ";"VYBER";500.00;9500.00;"";;\n', encoding="utf-8")
    (d / "disp.asc").write_text('"disp_id";"client_id";"account_id";"type"\n1;1;1;"OWNER"\n2;2;2;"OWNER"\n', encoding="utf-8")
    (d / "client.asc").write_text('"client_id";"birth_number";"district_id"\n1;"505101";1\n2;"786212";1\n', encoding="utf-8")


def test_load_timelines_window_and_scaling(tmp_path):
    write_mini_berka(tmp_path)
    df = load_timelines(tmp_path, days=365)
    assert len(df) == 4  # out transfers within 365 days of 1998-12-15
    assert df.amount.median() == TARGET_MEDIAN_VND
    first = df.sort_values("date").iloc[0]
    assert first.balance_before > first.amount
    assert df[df.recipient == "AB:111"].is_new_recipient.tolist() == [True, False]
    assert set(df[df.account_id == 1].age_group) == {"45+"}  # born 1950
    assert set(df[df.account_id == 2].age_group) == {"18-22"}  # born 1978 (female, month +50)


def test_deterministic_seed(berka_like, fanin):
    a = generate(berka_like, fanin, seed=7, demo_copies=1)
    b = generate(berka_like, fanin, seed=7, demo_copies=1)
    pd.testing.assert_frame_equal(a.drop(columns="request"), b.drop(columns="request"))


def test_scam_rate_and_every_scenario(berka_like, fanin):
    df = generate(berka_like, fanin, seed=1, demo_copies=1, scam_user_frac=0.6)
    assert FRAUD <= set(df.scenario)
    assert {"N1", "N2", "N3", "N4", "N5", "N6"} <= set(df.scenario)
    rate = df.label.mean()
    assert 0.02 < rate < 0.6


def test_requests_are_valid(berka_like, fanin):
    df = generate(berka_like, fanin, seed=2, demo_copies=1)
    for r in df.request.head(200):
        ScoreRequest(**r)


def test_task_scam_steps_increase(berka_like, fanin):
    df = generate(berka_like, fanin, seed=3, demo_copies=1, scam_user_frac=0.6)
    for _, s in df[df.scenario == "B1"].groupby("session_id"):
        amounts = [r["amount"] for r in s.sort_values("step").request]
        assert len(amounts) >= 3
        assert amounts == sorted(amounts)


def test_noise_rates(berka_like, fanin):
    df = generate(berka_like, fanin, seed=4, demo_copies=0, scam_user_frac=0.6)
    normal = df[df.scenario == "normal"]
    on_call = sum(r["on_call"] for r in normal.request) / len(normal)
    assert 0.002 < on_call < 0.03
    a1 = df[df.scenario == "A1"].groupby("session_id").request.first()
    assert sum(not r["on_call"] for r in a1) / len(a1) >= 0.1


def test_split_no_user_overlap(berka_like, fanin):
    df = generate(berka_like, fanin, seed=5, demo_copies=1)
    tr, va, te = split_by_user(df, seed=5)
    assert set(tr.user_id).isdisjoint(va.user_id) and set(tr.user_id).isdisjoint(te.user_id)
    assert len(tr) + len(va) + len(te) == len(df)


def test_recipient_not_new_after_first_step(berka_like, fanin):
    df = generate(berka_like, fanin, seed=6, demo_copies=1, scam_user_frac=0.6)
    scam = df[df.scenario.isin(FRAUD)]
    assert not any(r["is_new_recipient"] for r in scam[scam.step > 1].request)


def test_signals_are_not_all_on(berka_like, fanin):
    """addendum-hardening: >= 25% of scam sessions carry <= 2 of their scenario's expected signals."""
    from eval.diagnose import session_signal_count
    df = generate(berka_like, fanin, seed=10, demo_copies=0, scam_user_frac=0.9)
    counts = session_signal_count(df)
    assert (counts <= 2).mean() >= 0.25
    assert (counts >= 3).any()


def test_known_recipients_for_b4_and_a4(berka_like, fanin):
    df = generate(berka_like, fanin, seed=12, demo_copies=0, scam_user_frac=0.9)
    first = df[df.step == 1]
    b4 = [r["is_new_recipient"] for r in first[first.scenario == "B4"].request]
    assert len(b4) >= 4 and sum(not x for x in b4) / len(b4) >= 0.3
    assert not any(r["is_new_recipient"] for r in df[df.scenario == "A4"].request)


def test_hard_negatives_carry_some_risk_signals(berka_like, fanin):
    df = generate(berka_like, fanin, seed=13, demo_copies=0, hard_neg_frac=0.2)
    neg = df[df.scenario.str.startswith("N")]
    risky = [r.get("on_call") or r.get("pasted_account") or r.get("new_device") or r["topup_last_30m"] > 0
             or r["at"].hour >= 22 for r in neg.request]
    assert 0.25 <= sum(risky) / len(neg) <= 0.6


def test_normal_rows_have_some_two_way_flows(berka_like, fanin):
    df = generate(berka_like, fanin, seed=8, demo_copies=0)
    normal = df[df.scenario == "normal"]
    inbound = [any(t["direction"] == "in" for t in r["recent_to_recipient"]) for r in normal.request]
    assert 0.01 < sum(inbound) / len(normal) < 0.08


def test_normal_rows_have_some_split_payments(berka_like, fanin):
    df = generate(berka_like, fanin, seed=9, demo_copies=0)
    normal = df[df.scenario == "normal"]
    split = [sum(t["direction"] == "out" for t in r["recent_to_recipient"]) >= 1 for r in normal.request]
    assert 0.02 < sum(split) / len(normal) < 0.12


def test_wallet_like_normal_noise(berka_like, fanin):
    """Pasting the account number is common for new recipients; topping up before paying is common in a wallet."""
    df = generate(berka_like, fanin, seed=14, demo_copies=0)
    normal = df[df.scenario == "normal"]
    new = [r for r in normal.request if r["is_new_recipient"]]
    assert sum(r["pasted_account"] for r in new) / len(new) > 0.15
    assert 0.08 < sum(r["topup_last_30m"] > 0 for r in normal.request) / len(normal) < 0.25


def test_user_history_stats_look_only_backwards(tmp_path):
    write_mini_berka(tmp_path)
    df = load_timelines(tmp_path, days=365).sort_values("date")
    a1 = df[df.account_id == 1].reset_index(drop=True)  # 981002 1000, 981101 3000, 981201 2000 CZK
    k = TARGET_MEDIAN_VND / 2500
    assert a1.tx_count_30d.tolist() == [0, 1, 1]
    assert a1.tx_count_7d.tolist() == [0, 0, 0]
    assert pd.isna(a1.days_since_last_out[0]) and a1.days_since_last_out[1:].tolist() == [30, 30]
    assert pd.isna(a1.max_amount_90d[0]) and a1.max_amount_90d[2] == 3000 * k
    assert a1.new_recipients_30d.tolist() == [0, 1, 0]


def test_requests_carry_user_stats_without_future(berka_like, fanin):
    df = generate(berka_like, fanin, seed=15, demo_copies=0)
    normal = df[df.scenario == "normal"].sort_values("at")
    for _, g in normal.groupby("user_id"):
        ats = [r["at"] for r in g.request]
        for i, r in enumerate(g.request):
            past30 = sum(1 for t in ats[:i] if (r["at"] - t).days < 30 and t.date() < r["at"].date())
            assert r["user_tx_count_30d"] is None or r["user_tx_count_30d"] <= i
            assert r["user_tx_count_30d"] is None or r["user_tx_count_30d"] >= past30
        ScoreRequest(**g.request.iloc[-1])


def test_recurring_hard_negatives_have_history(berka_like, fanin):
    """N2 (monthly allowance) and N4 (hụi) repeat: the user's 90-day history already holds a similar amount."""
    df = generate(berka_like, fanin, seed=16, demo_copies=0, hard_neg_frac=0.2)
    for r in df[df.scenario.isin(["N2", "N4"])].request:
        assert r["user_max_amount_90d"] >= 0.95 * r["amount"]


def test_berka_household_payees_are_registered_orgs(tmp_path):
    write_mini_berka(tmp_path)
    df = load_timelines(tmp_path, days=365)
    assert df[df.recipient == "AB:111"].is_org.all()  # k_symbol SIPO (household payments)
    assert not df[df.recipient == "CD:222"].is_org.any()


def test_hard_negative_variants_and_org_flags(berka_like, fanin):
    df = generate(berka_like, fanin, seed=17, demo_copies=0, hard_neg_frac=0.3)
    neg = df[df.scenario.str.startswith("N")]
    assert set(neg.variant) == {"base", "risky"}
    assert set(df[~df.scenario.str.startswith("N")].variant) == {"base"}
    org = lambda code: sum(bool(r.get("recipient_is_registered_org")) for r in neg[neg.scenario == code].request) / max((neg.scenario == code).sum(), 1)
    assert org("N1") > 0.7 and org("N6") > 0.3 and org("N2") == 0
    scam = df[df.label == 1]
    assert not any(r.get("recipient_is_registered_org") for r in scam[scam.scenario != "normal"].request)


def test_recipients_have_receivers_and_passthrough(berka_like, fanin):
    df = generate(berka_like, fanin, seed=18, demo_copies=0, scam_user_frac=0.6)
    for r in df.request.head(300):
        assert r.get("recipient_unique_receivers_24h", 0) >= 0 and 0 <= r.get("recipient_passthrough_ratio", 0) <= 1


def test_scam_rows_record_injected_signals(berka_like, fanin):
    df = generate(berka_like, fanin, seed=19, demo_copies=0, scam_user_frac=0.6)
    scam = df[df.scenario.isin(FRAUD)]
    assert scam.true_signals.map(len).gt(0).mean() > 0.9
    for _, r in scam.iterrows():
        req = r.request
        if req.get("on_call"):
            assert "on_call" in r.true_signals
        if req["topup_last_30m"] > 0:
            assert "topup" in r.true_signals
    assert df[df.scenario == "normal"].true_signals.map(len).eq(0).all()
