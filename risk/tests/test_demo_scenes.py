"""Task 12: the integration pack Backend/Frontend use — every step of scenes.json through the real /score API."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import scorer
from app.main import app
from app.model import RiskModel

SCENES = json.loads((Path(__file__).resolve().parent.parent / "demo" / "scenes.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def model(monkeypatch):
    monkeypatch.setattr(scorer, "_model", RiskModel.load())


@pytest.mark.parametrize("scene", ["scene1", "scene2"])
def test_scene_steps_through_api(scene):
    client = TestClient(app)
    for step in SCENES[scene]["steps"]:
        r = client.post("/score", json=step["request"])
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["level"] in step["expect"]["levels"], (step["label"], body["score"], body["level"])
        for c in step["expect"].get("codes_include", []):
            assert c in body["reason_codes"]
        if "likely_scenario" in step["expect"]:
            assert body["likely_scenario"]["code"] == step["expect"]["likely_scenario"]
