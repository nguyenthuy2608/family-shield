"""pii_scrub (spec §10): remove identifiers before any text reaches an LLM or a log."""
import re

MAX_LEN = 200
HONORIFICS = {"anh", "chị", "chú", "cô", "em", "ông", "bà", "mẹ", "bố", "má", "cha", "bác", "dì", "cậu", "mợ", "thím",
              "cháu", "con", "bạn"}
# most common Vietnamese family names: "Nguyễn Văn An" is a name even without an honorific
SURNAMES = {"nguyễn", "trần", "lê", "phạm", "hoàng", "huỳnh", "phan", "vũ", "võ", "đặng", "bùi", "đỗ", "hồ", "ngô",
            "dương", "lý", "đinh", "trịnh", "đào", "mai", "lương", "trương", "đoàn", "lâm", "tô", "hà"}

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"https?://\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|vn|net|org|top|xyz|info|io|me|site|online|link|app|cc|gov)"
                  r"\b(?:/\S*)?", re.IGNORECASE)
_DIGITS = re.compile(r"\+?\d(?:[\s.\-]{0,2}\d){7,}")  # >= 8 digits, up to 2 separator chars between them
# 6-7 digit account numbers only next to an account keyword (a bare 1500000 is usually an amount)
_SHORT_ACCOUNT = re.compile(r"((?<!\w)(?:stk|tk|số tài khoản|tài khoản|so tai khoan|tai khoan)\W{0,3})"
                            r"(\d(?:[\s.\-]?\d){5,6})(?![\d\w])", re.IGNORECASE)


def _number(m: re.Match) -> str:
    raw = m.group(0)
    d = re.sub(r"\D", "", raw)
    if (raw.startswith("+84") and len(d) == 11) or (d.startswith("84") and len(d) == 11) or \
            (d.startswith("0") and len(d) in (10, 11)):
        return "[SĐT]"
    if len(d) == 12:
        return "[CCCD]"
    return "[STK]"  # 8–19 digits (longer runs too: never leave >= 8 digits)


def _capitalised(tok: str) -> bool:
    return tok[:1].isupper() and tok[:1].isalpha()


def _names(text: str) -> str:
    tokens = text.split(" ")
    out, i = [], 0
    while i < len(tokens):
        tok = tokens[i]
        word = tok.strip(",.;:!?").lower()
        honorific = word in HONORIFICS and tok == tok.rstrip(",.;:!?")
        surname = word in SURNAMES and _capitalised(tok) and i + 1 < len(tokens) and _capitalised(tokens[i + 1])
        if honorific or surname:
            start = i + 1 if honorific else i
            j = start
            while j < len(tokens) and _capitalised(tokens[j]):
                j += 1
            if j > start:
                tail = re.sub(r"^.*?([^\w]*)$", r"\1", tokens[j - 1])  # keep trailing punctuation
                out += ([tok] if honorific else []) + ["[TÊN]" + tail]
                i = j
                continue
        out.append(tok)
        i += 1
    return " ".join(out)


def round_amount(amount: int | float) -> int:
    """Spec §10: the LLM sees amounts rounded to 2 significant digits (1 234 567 -> 1 200 000)."""
    if amount <= 0:
        return int(amount)
    mag = 10 ** max(len(str(int(amount))) - 2, 0)
    return int(int(amount / mag + 0.5) * mag)


def scrub_value(v):
    """pii_scrub every string inside a JSON-like value (ctx fields written by api/)."""
    if isinstance(v, str):
        return pii_scrub(v)
    if isinstance(v, dict):
        return {k: scrub_value(x) for k, x in v.items()}
    if isinstance(v, list):
        return [scrub_value(x) for x in v]
    return v


def pii_scrub(text: str) -> str:
    text = _EMAIL.sub("[EMAIL]", text)
    text = _URL.sub("[URL]", text)
    text = _DIGITS.sub(_number, text)
    text = _SHORT_ACCOUNT.sub(r"\1[STK]", text)
    text = _names(text)
    return text[:MAX_LEN]
