from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel

from app.schemas import LikelyScenario

PATH = Path(__file__).resolve().parent.parent / "data" / "scenarios.yaml"


class Guide(BaseModel):
    signs: list[str]
    advice: str
    call_script: list[str]


class Scenario(BaseModel):
    code: str
    name: str
    group: Literal["A", "B", "X", "neg"]
    params: dict = {}
    signals: list[str] = []
    guide: Guide | None = None
    sources: list[str] = []
    assumption: bool = False


@lru_cache
def load_scenarios() -> list[Scenario]:
    return [Scenario(**s) for s in yaml.safe_load(PATH.read_text(encoding="utf-8"))]


def by_code(code: str) -> Scenario:
    return next(s for s in load_scenarios() if s.code == code)


def likely_scenario(codes: list[str], f: dict[str, float]) -> LikelyScenario:
    """Deterministic table from spec §7b; first match wins."""
    c = set(codes)
    rules = [
        ("REMOTE_ACCESS_ACTIVE" in c, "A2", "high"),
        ("FAMILY_ALERT" in c, "X1", "high"),
        ("ESCALATING_CHAIN" in c and f["inbound_bait"] > 0, "B1", "high"),
        ("ON_CALL_DURING_TRANSFER" in c and ({"HIGH_AMOUNT_RATIO", "TOPUP_THEN_OUT"} & c), "A1", "high"),
        ("ON_CALL_DURING_TRANSFER" in c and "UNUSUAL_AMOUNT" in c, "A3", "medium"),
        ("ESCALATING_CHAIN" in c, "B1", "medium"),
    ]
    for hit, code, match in rules:
        if hit:
            return LikelyScenario(code=code, name=by_code(code).name, match=match)
    return LikelyScenario()
