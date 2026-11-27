from fastapi import FastAPI

app = FastAPI(title="Family Shield API")


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
