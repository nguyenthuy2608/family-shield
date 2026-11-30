"""Task 19: counterfactual explanations — switch off one user-changeable signal, re-score, keep <= 2 that lower risk.
on_call and remote_access_app are monotone (↑) in the model; pasted_account is not constrained (switching it off can
raise the score by a few points). Only toggles whose re-score is strictly lower are shown, so the text never claims
a reduction that does not happen."""
from app.rules import level_of

TOGGLES = {  # request field -> phrase ("Nếu ...")
    "on_call": "không đang nghe điện thoại",
    "remote_access_app": "tắt ứng dụng điều khiển từ xa",
    "pasted_account": "tự nhập số tài khoản thay vì dán từ tin nhắn",
}
MAX_CF = 2


def counterfactuals(req, score: int) -> list[dict]:
    from app.scorer import score_request  # local: scorer imports this module
    out = []
    for field, phrase in TOGGLES.items():
        if not getattr(req, field):
            continue
        s = score_request(req.model_copy(update={field: False}), with_counterfactuals=False).score
        if s < score:
            out.append({"signal": field, "score": s, "level": level_of(s),
                        "text": f"Nếu {phrase}, rủi ro còn {level_of(s)} ({s} điểm)."})
    return sorted(out, key=lambda c: c["score"])[:MAX_CF]
