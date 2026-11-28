"""Part E.6: the /score example in docs/api-contract.md stays valid against the code (request parses, response
fields match ScoreResponse)."""
import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.schemas import ScoreRequest, ScoreResponse

CONTRACT = Path(__file__).resolve().parents[2] / "docs" / "api-contract.md"


def _score_examples() -> tuple[dict, dict]:
    text = CONTRACT.read_text(encoding="utf-8")
    block = text[text.index("### `POST /score`"):]
    block = block[block.index("```json") + 7: block.index("```", block.index("```json") + 7)]
    req_txt = block[block.index("{"): block.index("// response")]
    resp_txt = block[block.index("// response") + len("// response"):]
    strip = lambda s: re.sub(r"//.*", "", s)  # noqa: E731
    return json.loads(strip(req_txt)), json.loads(strip(resp_txt))


def test_contract_request_parses_and_response_fields_match():
    req, resp = _score_examples()
    ScoreRequest(**req)
    assert set(resp) == set(ScoreResponse.model_fields)
    live = TestClient(app).post("/score", json=req).json()
    assert set(live) == set(resp)
    assert set(live["likely_scenario"]) == set(resp["likely_scenario"])
