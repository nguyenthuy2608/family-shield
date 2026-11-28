from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RecentTx(BaseModel):
    amount: int = Field(ge=0)
    at: datetime
    direction: Literal["out", "in"]


class Coaching(BaseModel):
    coached: int = Field(default=0, ge=0, le=1)
    secrecy_requested: int = Field(default=0, ge=0, le=1)
    urgency_pressure: int = Field(default=0, ge=0, le=1)


class ScoreRequest(BaseModel):
    """Raw transfer data sent by api/. Amounts in VND."""

    at: datetime
    amount: int = Field(gt=0)
    balance: int = Field(ge=0)
    user_median_amount: int = Field(default=0, ge=0)
    is_new_recipient: bool = False
    recipient_flagged: bool = False
    recipient_account_age_days: int = Field(default=365, ge=0)
    recipient_unique_senders_24h: int = Field(default=0, ge=0)
    recipient_report_count: int = Field(default=0, ge=0)
    on_call: bool = False
    remote_access_app: bool = False
    pasted_account: bool = False
    new_device: bool = False
    family_alert_24h: bool = False
    note_risky_keyword: bool = False
    topup_last_30m: int = Field(default=0, ge=0)
    recent_to_recipient: list[RecentTx] = []
    coaching: Coaching = Coaching()


class LikelyScenario(BaseModel):
    code: str | None = None
    name: str | None = None
    match: Literal["high", "medium", "none"] = "none"


class ScoreResponse(BaseModel):
    score: int
    level: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    reason_codes: list[str]
    engine: Literal["model", "rules"]
    model_version: str
    contributions: dict[str, float]
    likely_scenario: LikelyScenario
