from datetime import datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator

VN = timezone(timedelta(hours=7))


def to_vn(v: datetime) -> datetime:
    """All times in Vietnam time: naive -> assumed +07:00, aware (e.g. UTC 'Z') -> converted (final review #5)."""
    return v.replace(tzinfo=VN) if v.tzinfo is None else v.astimezone(VN)


class RecentTx(BaseModel):
    amount: int = Field(ge=0)
    at: datetime
    direction: Literal["out", "in"]

    _vn = field_validator("at")(lambda cls, v: to_vn(v))


# coach 'Ai đang yêu cầu bạn chuyển khoản này?' — scenario model only, never the risk score
CallerIdentity = Literal["other", "authority", "relative_news", "acquaintance", "job_invest"]


class Coaching(BaseModel):
    coached: int = Field(default=0, ge=0, le=1)
    secrecy_requested: int = Field(default=0, ge=0, le=1)
    urgency_pressure: int = Field(default=0, ge=0, le=1)
    caller_identity: CallerIdentity | None = None  # None = not asked / not answered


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
    recipient_under_review: bool = False  # warning-list status 'verifying' (Task 15): counts as a report, no floor
    recipient_is_registered_org: bool = False  # school / merchant / organisation registered with the wallet (api/)
    recipient_unique_receivers_24h: int = Field(default=0, ge=0)  # distinct accounts the recipient paid in 24h
    recipient_passthrough_ratio: float = Field(default=0.0, ge=0, le=1)  # share of 24h inflow paid out again
    on_call: bool = False
    remote_access_app: bool = False
    pasted_account: bool = False
    new_device: bool = False
    family_alert_24h: bool = False
    note_risky_keyword: bool = False
    topup_last_30m: int = Field(default=0, ge=0)
    recent_to_recipient: list[RecentTx] = []
    coaching: Coaching = Coaching()
    # user behaviour from api/'s own history (optional; None = unknown -> neutral features)
    user_tx_count_7d: int | None = Field(default=None, ge=0)
    user_tx_count_30d: int | None = Field(default=None, ge=0)
    user_amount_p90_90d: int | None = Field(default=None, ge=0)
    user_max_amount_90d: int | None = Field(default=None, ge=0)
    user_usual_hours: list[int] | None = Field(default=None, min_length=2, max_length=2)  # [from_hour, to_hour]
    days_since_last_out: int | None = Field(default=None, ge=0)
    user_new_recipients_30d: int | None = Field(default=None, ge=0)
    # sender's age group: used only by the likely-scenario model, never by the risk score
    user_age_group: Literal["18-22", "23-44", "45+"] | None = None

    _vn = field_validator("at")(lambda cls, v: to_vn(v))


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
    counterfactuals: list[str] | None = None  # Task 19: <= 2 "Nếu ..., rủi ro còn ..." at HIGH/CRITICAL
