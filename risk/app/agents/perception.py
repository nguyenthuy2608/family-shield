"""Perception (addendum-all §10): normalise a user message and extract intent, urgency, distress, coaching cues.
Rules first (cheap, deterministic); callers may ask the LLM only when confidence is low."""
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

from app.pii import pii_scrub

NORMALIZE_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "vi_normalize.yaml"

CUES = {
    "secrecy_requested": ["khong duoc noi", "dung noi", "giu bi mat", "khong duoc ke", "dung ke", "khong noi voi ai",
                          "khong cho ai biet", "bi mat", "khong duoc bao", "dung bao"],
    "urgency_pressure": ["chuyen ngay", "ngay lap tuc", "gap", "khan cap", "phut", "het han", "kip", "lien bay gio",
                         "nhanh len", "nhanh nhanh", "khan truong", "chuyen lien", "ngay bay gio"],
    "coached": ["huong dan", "bao chuyen", "bao bam", "yeu cau chuyen", "cong an yeu cau", "chung minh tai san",
                "dang nghe may", "dang goi", "ben ngan hang", "lam nhiem vu", "hoa hong", "mo khoa", "xac minh tai khoan",
                "cai ung dung", "doc ma", "bao lam", "nguoi ta bao", "ho bao"],
}
PII_TAGS = ["[SĐT]", "[STK]", "[CCCD]", "[EMAIL]", "[URL]", "[TÊN]"]
NEGATORS = ["khong co ai", "khong ai", "chua co ai", "chua ai", "chang ai", "khong he"]
DISTRESS = ["bi bat", "de doa", "bat coc", "cuu voi", "nguy hiem", "so qua", "tien chuoc", "danh dap", "bi giam", "bi giu o", "giu con",
            "hoang", "run qua"]
INTENTS = {  # first match wins (order matters)
    "urgent_safety": DISTRESS,
    "how_to_verify": ["hoi gi", "kiem tra", "goi cho", "xac minh", "hoi the nao", "nen hoi", "hoi nhu nao", "hoi ra sao",
                      "hoi sao", "hoi j", "noi gi voi"],
    "what_if": ["neu khong", "gia su", "neu nhu", "thi sao"],
    "why_risky": ["vi sao", "tai sao", "sao lai", "ly do", "nguy hiem khong", "co phai lua", "bi lua", "lua dao khong",
                  "co lua", "bi sao", "bi gi", "lam sao vay"],
    "contacts": ["so dien thoai", "tong dai", "lien he", "bao cong an", "trinh bao", "hotline"],
    "second_scam_warning": ["lay lai tien", "thu hoi", "ho tro lay lai", "phi thu hoi"],
    "inform_family": ["bao nguoi nha", "nhan cho", "bao cho con", "bao cho me", "bao gia dinh"],
    "how_it_works": ["giu tien", "dong y", "du lieu", "tat", "hoat dong", "rieng tu", "chia se", "chan duoc",
                     "chan tien", "bao lau", "thong tin gi", "xem duoc", "co tac dung", "chac chan khong", "co sai",
                     "bao nhieu tien", "so tien"],
    "next_step": ["lam gi", "buoc", "tiep theo", "phai lam sao", "gio sao", "lam sao", "lam j", "lm j"],
}


AFFIRM = ["co", "dung", "dung roi", "da co", "da", "phai", "u", "uh", "um", "vang", "ok", "dung vay"]
DENY = ["khong", "chua", "khong co", "da khong"]


def answer_polarity(text: str) -> str | None:
    """Leading yes/no in a free-text answer ("đúng rồi, ..." / "không, ...") -> "yes" | "no" | None."""
    words = normalize(text).split()
    head2, head1 = " ".join(words[:2]), (words[0] if words else "")
    if head2 in DENY or head1 in ("khong", "chua"):
        return "no"
    if head2 in AFFIRM or head1 in AFFIRM:
        return "yes"
    return None


@dataclass
class Perception:
    normalized: str
    intent: str
    urgency: str  # low | high
    distress: bool
    coached_cues: list[str] = field(default_factory=list)
    pii_found: bool = False
    confidence: float = 0.4


def strip_accents(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


@lru_cache(maxsize=1)
def _teencode() -> dict[str, str]:
    raw = yaml.safe_load(NORMALIZE_PATH.read_text(encoding="utf-8"))
    return {strip_accents(str(k)).lower(): v for k, v in raw.items()}


def normalize(text: str) -> str:
    t = strip_accents(text.lower())
    t = re.sub(r"(\d+)\s*p\b", r"\1 phut", t)  # "15p" = 15 phút
    t = re.sub(r"[^\w\s\[\]]", " ", t)
    words = [_teencode().get(w, w) for w in t.split()]
    return " ".join(words)


def _has(text: str, phrase: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text) is not None


def _negated(text: str, phrase: str) -> bool:
    i = text.find(phrase)
    window = text[max(0, i - 20):i]
    return any(n in window for n in NEGATORS) or re.search(r"(?:khong|chua|khong can)\s+$", window) is not None


MEET = ["da gap", "gap truc tiep", "gap mat", "gap nguoi", "gap ai", "gap chu", "gap ban", "gap duoc", "chua gap",
        "gap roi", "duoc gap", "gap lai", "di gap"]


def _urgent_gap(text: str, norm: str) -> bool:
    """'gap' is gấp (urgent) or gặp (meet) once accents are gone."""
    if text != strip_accents(text):  # accented input: trust the accents
        return "gấp" in text.lower()
    return _has(norm, "gap") and not any(_has(norm, m) for m in MEET)


EXTORTION = ["bat coc", "tien chuoc", "de doa", "bi bat", "danh dap"]  # being threatened = being coerced


# shortcut: rules only; no LLM call when confidence is low | upgrade: LLM JSON perception behind the cache when confidence < 0.6
def perceive(text: str) -> Perception:
    scrubbed = pii_scrub(text)
    norm = normalize(scrubbed)
    cues = [f for f, phrases in CUES.items()
            if any(_has(norm, p) and (f == "secrecy_requested" or not _negated(norm, p))
                   and (p != "gap" or _urgent_gap(scrubbed, norm)) for p in phrases)]
    if _has(norm, "dang goi cho") and "coached" in cues and not any(
            _has(norm, p) for p in CUES["coached"] if p not in ("dang goi",)):
        cues.remove("coached")  # the user is the one calling (e.g. their child), not being called
    distress = any(_has(norm, p) for p in DISTRESS)
    if any(_has(norm, p) for p in EXTORTION) and "coached" not in cues:
        cues.append("coached")
    intent = next((name for name, phrases in INTENTS.items() if any(_has(norm, p) for p in phrases)), "off_topic")
    if intent == "off_topic" and re.search(r"\bhoi \w+ (gi|nhu nao|the nao|ra sao|sao)\b", norm):
        intent = "how_to_verify"  # "hỏi con như nào", "hỏi mẹ gì"
    if intent in ("off_topic", "next_step") and re.search(
            r"\b(bao|ke|nhan|noi)( cho| voi| giup)? (con|me|bo|gia dinh|nguoi nha|nguoi than|vo|chong|em|giup)\b", norm):
        intent = "inform_family"  # "báo cho gia đình", "báo con", "kể với bố mẹ", "nhắn giúp em"
    return Perception(normalized=norm, intent=intent, urgency="high" if distress or "urgency_pressure" in cues else "low",
                      distress=distress, coached_cues=cues, pii_found=any(t in scrubbed and t not in text for t in PII_TAGS),
                      confidence=0.9 if intent != "off_topic" or cues else 0.4)
