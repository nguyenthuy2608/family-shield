from fastapi import FastAPI

from app.scorer import score_request
from app.schemas import ScoreRequest, ScoreResponse

app = FastAPI(title="Family Shield Risk")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/score", response_model=ScoreResponse)
def score(req: ScoreRequest) -> ScoreResponse:
    return score_request(req)
