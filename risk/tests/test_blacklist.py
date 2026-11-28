import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import blacklist
from app.features import build_features
from app.main import app
from app.reasons import apply_floors
from app.schemas import ScoreRequest


@pytest.mark.parametrize("raw,kind,norm", [
    ("vcb 0011 0023 45678", "account", "VCB:0011002345678"),
    ("VCB:0011-0023-45678", "account", "VCB:0011002345678"),
    ("0912 345 678", "phone", "+84912345678"),
    ("+84 912.345.678", "phone", "+84912345678"),
    ("84912345678", "phone", "+84912345678"),
])
def test_normalize(raw, kind, norm):
    assert blacklist.normalize(raw, kind) == norm


def test_same_hash_for_equivalent_inputs():
    a = blacklist.hash_id(blacklist.normalize("vcb 0011 0023 45678", "account"))
    b = blacklist.hash_id(blacklist.normalize("VCB:0011-0023-45678", "account"))
    assert a == b and re.fullmatch(r"[A-Za-z0-9_-]{43}", a)


def test_local_provider_matches_with_source(tmp_path):
    path = tmp_path / "bl.yaml"
    blacklist.add_entry(path, "DEMOBANK:111222333", "account", "demo", "internal", "scam")
    blacklist.add_entry(path, "+84900000001", "phone", "demo", "internal", "verifying")
    prov = blacklist.LocalListProvider(path)
    h1 = blacklist.hash_id("DEMOBANK:111222333")
    h2 = blacklist.hash_id("+84900000001")
    r = prov.check([h1, h2, blacklist.hash_id("X:1")])
    assert r["flagged"] and r["under_review"] and {m["status"] for m in r["matches"]} == {"scam", "verifying"}
    assert all(m["source"] == "demo" for m in r["matches"])
    assert "111222333" not in path.read_text() and "900000001" not in path.read_text()


def test_committed_file_has_no_long_digit_runs():
    text = Path(blacklist.BLACKLIST_PATH).read_text(encoding="utf-8")
    assert not re.search(r"\d{8,}", text)


def test_official_provider_is_a_stub():
    with pytest.raises(NotImplementedError):
        blacklist.OfficialApiProvider().check(["x"])


def test_verifying_raises_reports_but_no_floor():
    req = ScoreRequest(at="2026-12-01T10:00:00", amount=200_000, balance=5_000_000, recipient_under_review=True)
    f = build_features(req)
    assert f["recipient_report_count"] >= 1
    score, codes = apply_floors(f, 10, [])
    assert score == 10  # no floor for 'verifying'


def test_endpoint():
    demo = blacklist.hash_id(blacklist.normalize("DEMOBANK:999000111", "account"))
    r = TestClient(app).post("/blacklist/check", json={"identifiers": [demo]}).json()
    assert r["flagged"] and r["matches"][0]["source"] == "demo"
    assert TestClient(app).post("/blacklist/check", json={"identifiers": ["nope"]}).json()["flagged"] is False


def test_explanation_and_brief_name_the_source(monkeypatch):
    from app import assist, explain
    from app.agents import context
    from tests.test_agents_core import make_ctx
    monkeypatch.setenv("AGENT_CONTEXT_SECRET", "s")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    r = explain.explain(["FLAGGED_RECIPIENT"], "user", source="Công an tỉnh X, 01/12/2026")
    assert "(nguồn: Công an tỉnh X, 01/12/2026)" in r["message"]
    ctx = make_ctx(reason_codes=["FLAGGED_RECIPIENT", "NEW_RECIPIENT"],
                   blacklist_source={"source": "demo", "status": "scam"})
    assert "(nguồn: demo)" in assist.brief(ctx, context.sign(ctx))["why"]
    body = TestClient(app).post("/explain", json={"reason_codes": ["FLAGGED_RECIPIENT"], "blacklist_source": "demo"}).json()
    assert "(nguồn: demo)" in body["message"]
