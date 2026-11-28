"""Part E.4: measure a running deployment (10 calls per endpoint) -> reports/latency.md. Publish only measured numbers.

python -m scripts.measure_latency --base-url http://localhost:8001 [--secret $AGENT_CONTEXT_SECRET]
"""
import argparse
import hashlib
import hmac
import json
import statistics
import time
from datetime import date
from pathlib import Path

import httpx

OUT = Path(__file__).resolve().parent.parent / "reports" / "latency.md"


def _sign(ctx: dict, secret: str) -> str:
    return hmac.new(secret.encode(), json.dumps(ctx, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(),
                    hashlib.sha256).hexdigest()


def main(base: str, secret: str | None, n: int = 10) -> str:
    scenes = json.loads((Path(__file__).resolve().parent.parent / "demo" / "scenes.json").read_text(encoding="utf-8"))
    req = scenes["scene1"]["steps"][0]["request"]
    calls = {"/health": ("get", None), "/score": ("post", req),
             "/explain": ("post", {"reason_codes": ["MULE_PATTERN", "NEW_RECIPIENT"], "audience": "guardian"}),
             "/coach/questions": ("post", {"reason_codes": ["ON_CALL_DURING_TRANSFER"]})}
    if secret:
        ctx = {"case_id": "lat", "role": "guardian", "ctx_version": 1, "exp": int(time.time()) + 900,
               "data": {"level": "CRITICAL", "score": 91, "reason_codes": ["MULE_PATTERN"], "relation": "mẹ của bạn",
                        "likely_scenario": {"code": "A1", "match": "high"}, "status": "HELD"}}
        body = {"ctx": ctx, "sig": _sign(ctx, secret)}
        calls["/assist/brief"] = ("post", body)
        calls["/assist/chat"] = ("post", {**body, "question": "Mình nên hỏi mẹ gì?", "history": []})
    rows = []
    with httpx.Client(base_url=base, timeout=30) as c:
        for path, (method, payload) in calls.items():
            lat, mode = [], None
            for _ in range(n):
                t0 = time.perf_counter()
                r = c.get(path) if method == "get" else c.post(path, json=payload)
                lat.append((time.perf_counter() - t0) * 1000)
                mode = (r.json() or {}).get("llm_mode") if r.headers.get("content-type", "").startswith("application/json") else None
            rows.append(f"| {path} | {min(lat):.0f} | {statistics.median(lat):.0f} | {max(lat):.0f} | {r.status_code} | {mode or '–'} |")
    md = "\n".join([f"# Độ trễ đo trên {base} – {date.today().isoformat()}", "",
                    f"{n} lượt / endpoint, tuần tự, từ máy đo. Chỉ công bố số đã đo.", "",
                    "| Endpoint | min ms | median ms | max ms | HTTP | llm_mode |", "|---|---|---|---|---|---|", *rows]) + "\n"
    OUT.write_text(md, encoding="utf-8")
    return md


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--secret")
    ap.add_argument("-n", type=int, default=10)
    a = ap.parse_args()
    print(main(a.base_url, a.secret, a.n))
