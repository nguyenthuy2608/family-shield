"""Task 5 gates, read from the committed evaluation (models/v2/metrics.json) — runs in CI without raw data."""
import json
from pathlib import Path

METRICS = json.loads((Path(__file__).resolve().parent.parent / "models" / "v2" / "metrics.json").read_text())
SC = METRICS["scorecard"]


def test_metrics_are_from_holdout():
    assert METRICS["split"] == "holdout" and SC["benchmark_version"] == "v2"


def test_gate_a1_recall():
    assert SC["recall_by_scenario"]["A1"] >= 0.90


def test_gate_fpr_on_real_berka():
    assert SC["fpr_high_real_berka"] <= 0.01


def test_gate_latency_p95():
    assert METRICS["latency"]["p95_ms"] < 100 and SC["latency_p95_ms"] < 100


def test_gate_hard_negatives_base_cases():
    assert all(v <= 0.20 for v in SC["fpr_high_hard_negatives"].values())


def test_pitch_numbers_match_committed_metrics():
    from scripts.pitch_numbers import OUT, build
    assert OUT.read_text(encoding="utf-8") == build()
