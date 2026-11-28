"""pii_scrub (spec §10): remove identifiers before any text reaches an LLM or a log."""
import re

MAX_LEN = 200
HONORIFICS = {"anh", "chị", "chú", "cô", "em", "ông", "bà"}

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"https?://\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|vn|net|org|top|xyz|info|io|me|site|online|link|app|cc|gov)"
                  r"\b(?:/\S*)?", re.IGNORECASE)
_DIGITS = re.compile(r"\+?\d(?:[\s.\-]?\d){7,}")  # >= 8 digits, optional single separators between them


def _number(m: re.Match) -> str:
    raw = m.group(0)
    d = re.sub(r"\D", "", raw)
    if (raw.startswith("+84") and len(d) == 11) or (d.startswith("84") and len(d) == 11) or \
            (d.startswith("0") and len(d) in (10, 11)):
        return "[SĐT]"
    if len(d) == 12:
        return "[CCCD]"
    return "[STK]"  # 8–19 digits (longer runs too: never leave >= 8 digits)


def _names(text: str) -> str:
    tokens = text.split(" ")
    out, i = [], 0
    while i < len(tokens):
        out.append(tokens[i])
        if tokens[i].lower() in HONORIFICS:
            j = i + 1
            while j < len(tokens) and tokens[j][:1].isupper() and tokens[j][:1].isalpha():
                j += 1
            if j > i + 1:
                tail = re.sub(r"^.*?([^\w]*)$", r"\1", tokens[j - 1])  # keep trailing punctuation
                out.append("[TÊN]" + tail)
                i = j
                continue
        i += 1
    return " ".join(out)


def pii_scrub(text: str) -> str:
    text = _EMAIL.sub("[EMAIL]", text)
    text = _URL.sub("[URL]", text)
    text = _DIGITS.sub(_number, text)
    text = _names(text)
    return text[:MAX_LEN]
