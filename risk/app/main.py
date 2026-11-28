import json
import time
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator

from app import aftercare as aftercare_mod
from app import assist as assist_mod
from app import blacklist as blacklist_mod
from app import coach as coach_mod
from app import protection as protection_mod
from app.agents.context import ContextError
from app.pii import pii_scrub
from app import explain as explain_mod
from app.reasons import TRIGGERS

from app.model import try_load
from app.scorer import score_request, set_model
from app.schemas import ScoreRequest, ScoreResponse

app = FastAPI(title="Family Shield Risk")
set_model(try_load())  # no/corrupt model -> rules engine


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest) -> ScoreResponse:
    return score_request(req)


class ExplainRequest(BaseModel):
    reason_codes: list[str]
    audience: Literal["user", "guardian"] = "user"
    blacklist_source: str | None = None  # from /blacklist/check matches[].source

    @field_validator("reason_codes")
    @classmethod
    def known_codes(cls, v: list[str]) -> list[str]:
        unknown = [c for c in v if c not in TRIGGERS]
        if unknown or len(v) > 3:
            raise ValueError(f"unknown codes {unknown} or more than 3")
        return v


@app.post("/explain")
def explain(req: ExplainRequest) -> dict:
    return explain_mod.explain(req.reason_codes, req.audience, source=req.blacklist_source)


class CoachQuestionsRequest(BaseModel):
    reason_codes: list[str] = []


class CoachAnswer(BaseModel):
    question_id: str
    button: Literal["yes", "no", "none"] = "none"
    text: str | None = None


class CoachParseRequest(BaseModel):
    answers: list[CoachAnswer]


@app.post("/coach/questions")
def coach_questions(req: CoachQuestionsRequest) -> dict:
    return {"questions": coach_mod.questions(req.reason_codes), "disclaimer": coach_mod.DISCLAIMER}


@app.post("/coach/parse")
def coach_parse(req: CoachParseRequest) -> dict:
    return coach_mod.parse([a.model_dump() for a in req.answers])


class SignedContext(BaseModel):
    ctx: dict
    sig: str


class AssistChatRequest(SignedContext):
    question: str
    history: list[dict] = []


@app.post("/assist/brief")
def assist_brief(req: SignedContext) -> dict:
    try:
        return assist_mod.brief(req.ctx, req.sig)
    except ContextError as e:
        raise HTTPException(status_code=401, detail=str(e))


@app.post("/assist/chat")
def assist_chat(req: AssistChatRequest) -> dict:
    try:
        return assist_mod.chat(req.ctx, req.sig, req.question, req.history)
    except ContextError as e:
        raise HTTPException(status_code=401, detail=str(e))


FEEDBACK_PATH = Path(__file__).resolve().parent.parent / "reports" / "agent_feedback.jsonl"


class AgentFeedback(BaseModel):
    trace_id: str
    rating: Literal["up", "down"]
    reason: str | None = None


@app.post("/agents/feedback")
def agents_feedback(req: AgentFeedback) -> dict:
    """addendum-all §15: thumbs up/down per answer, stored without PII for prompt tuning."""
    FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
    rec = {"trace_id": req.trace_id[:32], "rating": req.rating, "reason": pii_scrub(req.reason or ""), "at": int(time.time())}
    with FEEDBACK_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"ok": True}


class BlacklistCheck(BaseModel):
    identifiers: list[str]  # SHA-256 (base64url) of normalised identifiers, computed by api/


_blacklist = blacklist_mod.LocalListProvider()


@app.post("/blacklist/check")
def blacklist_check(req: BlacklistCheck) -> dict:
    """flagged -> api/ sets recipient_flagged (floor >= 80); under_review -> recipient_under_review (no floor)."""
    return _blacklist.check(req.identifiers[:20])


class ProtectionSuggest(BaseModel):
    member: dict
    history_stats: dict = {}
    recent_history: list[dict] | None = None  # ScoreRequest-shaped transfers of this member (<= 200)


@app.post("/protection/suggest")
def protection_suggest(req: ProtectionSuggest) -> dict:
    return protection_mod.suggest(req.member, req.history_stats, (req.recent_history or [])[:200])


@app.post("/aftercare/plan")
def aftercare_plan(req: SignedContext) -> dict:
    try:
        return aftercare_mod.plan(req.ctx, req.sig)
    except ContextError as e:
        raise HTTPException(status_code=401, detail=str(e))


@app.post("/aftercare/chat")
def aftercare_chat(req: AssistChatRequest) -> dict:
    try:
        return aftercare_mod.chat(req.ctx, req.sig, req.question, req.history)
    except ContextError as e:
        raise HTTPException(status_code=401, detail=str(e))
