from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel, field_validator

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

    @field_validator("reason_codes")
    @classmethod
    def known_codes(cls, v: list[str]) -> list[str]:
        unknown = [c for c in v if c not in TRIGGERS]
        if unknown or len(v) > 3:
            raise ValueError(f"unknown codes {unknown} or more than 3")
        return v


@app.post("/explain")
def explain(req: ExplainRequest) -> dict:
    return explain_mod.explain(req.reason_codes, req.audience)
