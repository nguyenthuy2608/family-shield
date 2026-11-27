"""Rule-based baseline. Model ML sẽ bổ sung/thay thế dần, giữ nguyên output."""
from pydantic import BaseModel


class TxFeatures(BaseModel):
    amount: int
    balance: int
    is_new_recipient: bool = False
    on_call: bool = False
    remote_access_app: bool = False
    hour: int = 12


RULES = [
    ("ON_CALL_DURING_TRANSFER", 35, lambda f: f.on_call),
    ("REMOTE_ACCESS_ACTIVE", 40, lambda f: f.remote_access_app),
    ("NEW_RECIPIENT", 20, lambda f: f.is_new_recipient),
    ("HIGH_AMOUNT_RATIO", 30, lambda f: f.balance > 0 and f.amount / f.balance >= 0.8),
    ("LATE_NIGHT", 10, lambda f: f.hour >= 22 or f.hour < 5),
]


LEVELS = [(80, "CRITICAL"), (60, "HIGH"), (30, "MEDIUM"), (0, "LOW")]


def level_of(score: int) -> str:
    return next(name for floor, name in LEVELS if score >= floor)


def score(f: TxFeatures) -> dict:
    hits = [(code, w) for code, w, check in RULES if check(f)]
    total = min(100, sum(w for _, w in hits))
    return {"score": total, "level": level_of(total), "reason_codes": [c for c, _ in hits]}
