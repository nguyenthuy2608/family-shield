"""Explanations of reason codes (spec §7): approved templates, optional LLM rewrite, validator, cache."""
import json
import re
from pathlib import Path

from app import llm

PROMPT_VERSION = "explain.v2"  # v2: neutral "bạn", guardian in 3rd person (v1 said "bác/cô chú")
CACHE_PATH = Path(__file__).resolve().parent.parent / "data" / "explain_cache.json"
SUBJECT = {"user": "Bạn", "guardian": "Người thân của bạn"}

# approved sentence per code; {s} = subject for the audience
TEMPLATES = {
    "ON_CALL_DURING_TRANSFER": "{s} đang nghe điện thoại trong lúc chuyển tiền.",
    "REMOTE_ACCESS_ACTIVE": "Máy đang bật ứng dụng điều khiển từ xa hoặc quyền trợ năng.",
    "NEW_RECIPIENT": "Đây là lần đầu chuyển cho người nhận này.",
    "HIGH_AMOUNT_RATIO": "Số tiền chuyển gần hết số dư trong ví.",
    "ESCALATING_CHAIN": "Có nhiều giao dịch qua lại với cùng người nhận trong thời gian ngắn.",
    "FLAGGED_RECIPIENT": "Tài khoản nhận nằm trong danh sách cảnh báo.",
    "TOPUP_THEN_OUT": "Tiền vừa được nạp vào ví rồi chuyển đi ngay.",
    "FAMILY_ALERT": "Một thành viên khác trong gia đình vừa có cảnh báo rủi ro.",
    "LATE_NIGHT": "Giao dịch diễn ra vào giờ khuya hoặc ngoài giờ quen.",
    "UNUSUAL_AMOUNT": "Số tiền lớn bất thường so với thói quen chuyển.",
    "COACHING_SIGNS": "Có dấu hiệu đang được người khác hướng dẫn hoặc hối thúc chuyển tiền.",
    "NEW_RECIPIENT_ACCOUNT": "Tài khoản nhận mới được mở gần đây.",
    "MULE_PATTERN": "Tài khoản nhận vừa nhận tiền từ nhiều người lạ.",
    "REPORTED_RECIPIENT": "Tài khoản nhận đã bị người khác báo cáo.",
    "NEW_DEVICE": "Giao dịch được thực hiện trên thiết bị mới.",
}
# words that show a code is being talked about (validator: no code outside the given list)
KEYWORDS = {
    "ON_CALL_DURING_TRANSFER": ["điện thoại", "cuộc gọi", "nghe máy"],
    "REMOTE_ACCESS_ACTIVE": ["điều khiển", "trợ năng", "từ xa"],
    "NEW_RECIPIENT": ["lần đầu", "người nhận mới"],
    "HIGH_AMOUNT_RATIO": ["số dư"],
    "ESCALATING_CHAIN": ["tăng dần", "qua lại", "nhiều lần", "nhiều giao dịch"],
    "FLAGGED_RECIPIENT": ["danh sách cảnh báo"],
    "TOPUP_THEN_OUT": ["nạp"],
    "FAMILY_ALERT": ["thành viên khác", "người thân khác"],
    "LATE_NIGHT": ["khuya", "giờ quen", "ban đêm"],
    "UNUSUAL_AMOUNT": ["bất thường"],
    "COACHING_SIGNS": ["hướng dẫn", "hối thúc", "bí mật"],
    "NEW_RECIPIENT_ACCOUNT": ["mới được mở", "mới mở"],
    "MULE_PATTERN": ["nhiều người"],
    "REPORTED_RECIPIENT": ["báo cáo"],
    "NEW_DEVICE": ["thiết bị mới", "máy mới"],
}
BANNED = ["an toàn", "chắc chắn", "cứ chuyển", "hãy chuyển", "otp", "mật khẩu", "100%"]
HONORIFICS = re.compile(r"(?<!\w)(bác|cô|chú|ông|bà|cô/chú)(?!\w)", re.IGNORECASE)
MAX_CHARS = 240
SYSTEM = (
    "Bạn viết lại lời cảnh báo cho ví điện tử bằng tiếng Việt đơn giản, ấm áp, dễ hiểu với mọi lứa tuổi. "
    "audience=user: viết cho chính người đang chuyển tiền, xưng hô 'bạn'. audience=guardian: viết cho người thân "
    "nhận cảnh báo, nhắc người chuyển là 'người thân của bạn' ở ngôi thứ ba, không khuyên người chuyển. "
    "Không dùng xưng hô bác, cô, chú, ông, bà. "
    "CHỈ dùng các ý trong 'template'; không thêm dấu hiệu, số liệu, tên, số điện thoại hay đường dẫn nào khác. "
    "Không kết luận giao dịch an toàn hay chắc chắn lừa đảo; không bảo người dùng chuyển tiền. "
    "Tối đa 2 câu, mỗi câu dưới 20 từ, không emoji. Trả JSON {\"message\": \"...\"}."
)


def _load_cache() -> dict:
    return json.loads(CACHE_PATH.read_text(encoding="utf-8")) if CACHE_PATH.exists() else {}


CACHE: dict = _load_cache()


def cache_key(codes: list[str], audience: str) -> str:
    return f"{audience}|{','.join(sorted(codes))}"


def sentence_count(msg: str) -> int:
    return len([s for s in re.split(r"[.!?]+(?:\s|$)", msg.strip()) if s.strip()])


def _lower_first(s: str) -> str:
    return s[:1].lower() + s[1:]


def template(codes: list[str], audience: str = "user", source: str | None = None) -> str:
    parts = [TEMPLATES[c].format(s=SUBJECT[audience]) for c in codes[:3]]
    if source and "FLAGGED_RECIPIENT" in codes[:3]:  # Task 15: name the warning-list source
        i = codes.index("FLAGGED_RECIPIENT")
        parts[i] = parts[i].rstrip(".") + f" (nguồn: {source})."
    if len(parts) <= 2:
        return " ".join(parts)
    return f"{parts[0]} {parts[1].rstrip('.')}, và {_lower_first(parts[2])}"


def validate(msg: str, codes: list[str]) -> bool:
    if not msg or len(msg) > MAX_CHARS or sentence_count(msg) > 2 or re.search(r"\d{4,}", msg):
        return False
    low = msg.lower()
    if any(b in low for b in BANNED) or HONORIFICS.search(msg):
        return False
    for code, words in KEYWORDS.items():
        if code not in codes and any(w in low for w in words):
            return False
    return any(w in low for c in codes for w in KEYWORDS[c])


def explain(codes: list[str], audience: str = "user", client=None, source: str | None = None) -> dict:
    """-> {message, reason_codes, source: cache|llm|template, llm_mode: live|template|cap_reached}"""
    base = {"reason_codes": codes}
    if not codes:
        return {**base, "message": "", "source": "template", "llm_mode": "template"}
    tpl = template(codes, audience, source)
    if source and "FLAGGED_RECIPIENT" in codes:  # exact source wording: approved template, no rewrite
        return {**base, "message": tpl, "source": "template", "llm_mode": "template"}
    cached = CACHE.get(cache_key(codes, audience))
    if cached and validate(cached, codes):
        return {**base, "message": cached, "source": "cache", "llm_mode": "live"}
    try:
        out, _ = llm.complete_json("explain", PROMPT_VERSION, SYSTEM,
                                   {"codes": codes, "audience": audience, "template": tpl}, client=client)
    except llm.LLMUnavailable as e:
        return {**base, "message": tpl, "source": "template", "llm_mode": e.mode}
    msg = str(out.get("message", "")).strip()
    if validate(msg, codes):
        return {**base, "message": msg, "source": "llm", "llm_mode": "live"}
    return {**base, "message": tpl, "source": "template", "llm_mode": "template"}
