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
    first = scam.step == 1
    assert all(r["is_new_recipient"] for r in scam[first].request)
    assert not any(r["is_new_recipient"] for r in scam[~first].request)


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
