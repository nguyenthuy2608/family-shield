from fastapi import FastAPI

from app.rules import TxFeatures, score

app = FastAPI(title="Family Shield Risk")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/score")
def score_tx(features: TxFeatures) -> dict:
    return score(features)
