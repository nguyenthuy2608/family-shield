"""Task 11: /score latency over the real FastAPI app (TestClient, in-process), 1000 calls on demo + case-bank requests."""
import json
import time

import numpy as np
from fastapi.testclient import TestClient

from app import scorer
from app.main import app
from app.model import RiskModel
from eval.harness import case_requests, load_case_bank


def bench(n: int = 1000) -> dict:
    scorer.set_model(RiskModel.load())
    scenes = json.load(open("demo/scenes.json", encoding="utf-8"))
    reqs = [s["request"] for sc in ("scene1", "scene2") for s in scenes[sc]["steps"]]
    reqs += [json.loads(json.dumps(r, default=str)) for c in load_case_bank() for r in case_requests(c)]
    client = TestClient(app)
    client.post("/score", json=reqs[0])  # warm-up
    lat = []
    for i in range(n):
        t0 = time.perf_counter()
        r = client.post("/score", json=reqs[i % len(reqs)])
        lat.append((time.perf_counter() - t0) * 1000)
        assert r.status_code == 200
    return {"n": n, "p50_ms": round(float(np.percentile(lat, 50)), 2), "p95_ms": round(float(np.percentile(lat, 95)), 2),
            "max_ms": round(float(max(lat)), 2), "engine": "model", "measured": time.strftime("%Y-%m-%d"),
            "how": "in-process FastAPI TestClient, single thread, includes JSON (de)serialisation"}


if __name__ == "__main__":
    print(json.dumps(bench(), indent=1))
