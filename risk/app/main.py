from fastapi import FastAPI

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
