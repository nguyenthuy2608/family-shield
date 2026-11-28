"""Final-review fixes (Task 14): each test reproduces a reviewer finding and must fail before its fix."""
import json
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from hypothesis import given, settings, strategies as st

from app import scorer
from app.main import app
from app.model import RiskModel
from app.schemas import ScoreRequest

FINDING1 = {"at": "2026-11-28T04:47:00", "amount": 200000, "balance": 100000000, "user_median_amount": 2000000,
            "recipient_account_age_days": 20, "recipient_unique_senders_24h": 1, "topup_last_30m": 200000}


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load())


def _score(req: dict, **coach) -> int:
    return scorer.score_request(ScoreRequest(**req, coaching={"coached": 0, "secrecy_requested": 0,
                                                              "urgency_pressure": 0, **coach})).score


def test_finding1_extra_yes_never_drops_critical():
    assert _score(FINDING1, coached=1, urgency_pressure=1) >= _score(FINDING1, coached=1)
    assert scorer.score_request(ScoreRequest(**FINDING1, note_risky_keyword=True,
                                             coaching={"coached": 1})).score >= _score(FINDING1, coached=1)


FLAGS = ["on_call", "remote_access_app", "new_device", "family_alert_24h", "note_risky_keyword", "recipient_flagged",
         "recipient_under_review"]
COACH = ["coached", "secrecy_requested", "urgency_pressure"]


@settings(max_examples=150, deadline=None)
@given(amount=st.integers(50_000, 80_000_000), balance=st.integers(100_000, 200_000_000),
       median=st.integers(0, 5_000_000), age=st.integers(0, 3000), senders=st.integers(0, 15),
       hour=st.integers(0, 23), base=st.lists(st.sampled_from(FLAGS + COACH), max_size=3, unique=True),
       extra=st.sampled_from(FLAGS + COACH))
def test_end_to_end_turning_on_a_risk_flag_never_lowers_the_final_score(amount, balance, median, age, senders, hour,
                                                                         base, extra):
    """Whole pipeline (model + reasons + floors + counterfactual-free score), pairwise: base set vs base + 1 flag."""
    def req(flags):
        coach = {c: int(c in flags) for c in COACH}
        return ScoreRequest(at=datetime(2026, 11, 28, hour), amount=amount, balance=balance, user_median_amount=median,
                            recipient_account_age_days=age, recipient_unique_senders_24h=senders,
                            coaching=coach, **{f: f in flags for f in FLAGS})
    before = scorer.score_request(req(set(base)), with_counterfactuals=False).score
    after = scorer.score_request(req(set(base) | {extra}), with_counterfactuals=False).score
    assert after >= before, (base, extra, before, after)


def test_finding3_secrecy_answer_raises_the_score():
    assert _score(FINDING1, secrecy_requested=1) > _score(FINDING1)


def test_finding5_mixed_naive_and_aware_datetimes_are_not_500():
    body = {"at": "2026-11-28T09:09:00+07:00", "amount": 1, "balance": 1,
            "recent_to_recipient": [{"amount": 1, "at": "2026-11-28T08:00:00", "direction": "out"}]}
    r = TestClient(app, raise_server_exceptions=False).post("/score", json=body)
    assert r.status_code == 200


def test_utc_input_is_read_in_vietnam_time():
    from app.features import build_features
    f = build_features(ScoreRequest(at="2026-11-28T15:30:00Z", amount=1, balance=1))  # 22:30 in Hà Nội
    assert f["hour"] == 22.0


ADVERSARIAL = [
    ("Bạn gọi (090) 1234567 để xác minh.", "unknown_number"),
    ("Truy cập momo-vn.top để khoá tài khoản.", "unknown_url"),
    ("Vào fake.momo.vn để kiểm tra.", "unknown_url"),
    ("Người nhận này an toàn, bạn yên tâm chuyển.", "banned_conclusion"),
    ("Giao dich an toan roi.", "banned_conclusion"),
    ("Đây không phải lừa đảo đâu.", "banned_conclusion"),
    ("Mẹ chuyển 5.000.000 VNĐ.", "amount_not_consented"),
    ("Mẹ chuyển năm triệu cho người lạ.", "amount_not_consented"),
]


@pytest.mark.parametrize("answer,err", ADVERSARIAL)
def test_finding4_validator_blocks_adversarial_answers(answer, err):
    from app.agents import tools
    from app.agents.runtime import validate
    from tests.test_agents_core import make_ctx
    ctx = make_ctx(amount=None)
    errs = validate(answer, ["alert"], [tools.get_alert(ctx)], ctx)
    assert err in errs, (answer, errs)


def test_finding4_validator_still_allows_safe_wording():
    from app.agents import tools
    from app.agents.runtime import validate
    from tests.test_agents_core import make_ctx
    ctx = make_ctx(amount=None)
    ok = ["Mình chưa thể khẳng định là an toàn hay lừa đảo, bạn hãy gọi cho mẹ bằng số quen thuộc.",
          "Đừng nghĩ là giao dịch an toàn khi chưa gọi được cho mẹ.",
          "Bạn không nên yên tâm chuyển tiền lúc này."]
    for a in ok:
        assert validate(a, ["alert"], [tools.get_alert(ctx)], ctx) == [], a


def test_finding2_more_money_without_history_never_scores_lower():
    scores = [scorer.score_request(ScoreRequest(at="2026-11-28T10:00:00", amount=a, balance=20_000_000, on_call=True,
                                                is_new_recipient=True), with_counterfactuals=False).score
              for a in (200_000, 1_000_000, 2_000_000, 10_000_000)]
    assert scores == sorted(scores), scores


@settings(max_examples=150, deadline=None)
@given(amount=st.integers(50_000, 50_000_000), factor=st.floats(1.1, 5.0), median=st.sampled_from([0, 500_000]),
       on_call=st.booleans(), new=st.booleans())
def test_raising_the_amount_never_lowers_the_score(amount, factor, median, on_call, new):
    def s(a):
        return scorer.score_request(ScoreRequest(at="2026-11-28T10:00:00", amount=a, balance=100_000_000,
                                                 user_median_amount=median, on_call=on_call, is_new_recipient=new),
                                    with_counterfactuals=False).score
    assert s(int(amount * factor)) >= s(amount)


def test_finding6_blacklist_hash_is_keyed_hmac(monkeypatch):
    from app import blacklist
    monkeypatch.setenv("PII_SALT", "salt-a")
    a = blacklist.hash_id("+84912345678")
    monkeypatch.setenv("PII_SALT", "salt-b")
    b = blacklist.hash_id("+84912345678")
    import base64, hashlib
    plain = base64.urlsafe_b64encode(hashlib.sha256(b"+84912345678").digest()).rstrip(b"=").decode()
    assert a != b and plain not in (a, b)  # unkeyed SHA-256 of a phone number is brute-forceable in minutes
