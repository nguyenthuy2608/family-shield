"""Task 16: personalised protection settings — age-group base rules, tuned on the member's own history.

The member's recent transfers are re-scored with the risk model (false alerts if notified), synthetic scam sessions of
the scenarios common for the age group are injected on top (recall). We pick the most protective setting with
<= 1 expected false alert per month and >= 95% of the best recall, with the highest amount threshold (fewest pings). The LLM only rephrases `reasons`.
"""
from datetime import datetime

import numpy as np
import pandas as pd

from app import llm
from app.schemas import ScoreRequest
from app.scorer import score_request

LEVELS = ["HIGH", "CRITICAL"]
MIN_AMOUNTS = [0, 500_000, 1_000_000, 2_000_000, 5_000_000, 10_000_000, 20_000_000]
BASE = {"45+": dict(auto_notify_level="CRITICAL", hold_minutes=15, chain_alert=False),
        "23-44": dict(auto_notify_level="CRITICAL", hold_minutes=15, chain_alert=False),
        "18-22": dict(auto_notify_level="CRITICAL", hold_minutes=15, chain_alert=True)}
MAX_FALSE_PER_MONTH = 1.0
RECALL_KEEP = 0.95  # keep >= 95% of the best recall on injected sessions
PROMPT_VERSION = "protection.v1"
SYSTEM = ("Viết 1-2 câu tiếng Việt đơn giản giải thích cài đặt bảo vệ, CHỈ dùng các ý trong 'reasons', không thêm số "
          "nào khác. Trả JSON {\"message\": \"...\"}.")
ORDER = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


def _sessions(age_group: str, median: float, balance: float, n: int = 12, seed: int = 0) -> list[list[dict]]:
    from app.scenarios import load_scenarios
    from data.aml import FANIN_PATH, load_profiles
    from data.generate import MIX, _scam_session
    rng = np.random.default_rng(seed)
    params = {s.code: s.params for s in load_scenarios()}
    fanin = load_profiles(FANIN_PATH) if FANIN_PATH.exists() else {"clean": {1: 1.0}, "laundering": {2: 1.0}}
    mix = MIX.get(age_group, MIX["23-44"])
    codes = list(mix)
    p = np.array(list(mix.values())) / sum(mix.values())
    anchor = pd.Series(dict(date=pd.Timestamp("2026-10-01"), balance_before=max(balance, 1_000_000), user_median=median))
    out = []
    for i in range(n):
        code = str(rng.choice(codes, p=p))
        out.append([r["request"] for r in _scam_session(rng, code, params[code], anchor, "probe", age_group, fanin, f"p{i}")])
    return out


def _months(history: list[dict]) -> float:
    ts = [pd.Timestamp(h["at"]) for h in history]
    return max((max(ts) - min(ts)).days / 30.0, 1.0) if ts else 1.0


def _level(req: dict) -> tuple[str, int]:
    r = score_request(ScoreRequest(**req))
    return r.level, req["amount"]


def suggest(member: dict, history_stats: dict, recent_history: list[dict] | None = None, client=None) -> dict:
    age = member.get("age_group", "23-44")
    base = dict(BASE.get(age, BASE["23-44"]))
    median = float(history_stats.get("median_amount") or 500_000)
    reasons = [f"Nhóm tuổi {age}: tự báo người thân ở mức {base['auto_notify_level']}, giữ {base['hold_minutes']} phút."]
    if base["chain_alert"]:
        reasons.append("Bật cảnh báo chuỗi chuyển tăng dần vì nhóm 18–22 hay gặp lừa làm nhiệm vụ.")
    level, min_amount, false_per_month = base["auto_notify_level"], 0, 0.0
    if recent_history:
        months = _months(recent_history)
        normal = [_level(h) for h in recent_history]
        balance = float(np.median([h.get("balance", median * 10) for h in recent_history]))
        probes = [[_level(r) for r in s] for s in _sessions(age, median, balance)]

        def stats(lv: str, amt: int) -> tuple[float, float]:
            fa = sum(ORDER[l] >= ORDER[lv] and a >= amt for l, a in normal) / months
            rec = np.mean([any(ORDER[l] >= ORDER[lv] and a >= amt for l, a in s) for s in probes]) if probes else 1.0
            return fa, float(rec)

        grid = {(lv, amt): stats(lv, amt) for lv in LEVELS for amt in MIN_AMOUNTS}
        best_recall = max(r for _, r in grid.values())
        ok = [(k, v) for k, v in grid.items() if v[0] <= MAX_FALSE_PER_MONTH and v[1] >= RECALL_KEEP * best_recall]
        if ok:  # earliest level (HIGH before CRITICAL), then the highest amount that keeps recall: fewest pings
            (level, min_amount), (false_per_month, _) = sorted(ok, key=lambda kv: (LEVELS.index(kv[0][0]), -kv[0][1]))[0]
        else:
            (level, min_amount), (false_per_month, _) = min(grid.items(), key=lambda kv: kv[1][0])
        if min_amount:
            reasons.append(f"Chỉ báo người thân với giao dịch từ {min_amount:,} đ vì các khoản quen thuộc của bạn thường nhỏ hơn.".replace(",", "."))
        if level == "HIGH":
            reasons.append("Báo người thân từ mức HIGH vì lịch sử của bạn hiếm khi bị cảnh báo nhầm.")
    out = {"hold_minutes": base["hold_minutes"], "auto_notify_level": level, "notify_min_amount": int(min_amount),
           "chain_alert": base["chain_alert"], "reasons": reasons,
           "expected_false_alerts_per_month": round(false_per_month, 2)}
    msg, mode = " ".join(reasons), "template"
    try:
        res, _ = llm.complete_json("protection", PROMPT_VERSION, SYSTEM, {"reasons": reasons}, max_tokens=120, client=client)
        cand = str(res.get("message", "")).strip()
        import re
        allowed = set(re.findall(r"\d+", " ".join(reasons)))
        if cand and set(re.findall(r"\d+", cand)) <= allowed and len(cand) <= 300:
            msg, mode = cand, "live"
    except llm.LLMUnavailable as e:
        mode = e.mode
    return {**out, "message": msg, "llm_mode": mode, "computed_at": datetime.now().isoformat(timespec="seconds")}
