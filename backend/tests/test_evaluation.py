"""Tests for M8 Intelligence Lab evaluation, splits, and micro P/R/F1 calculations."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.services.evaluation import (
    SYNTHETIC_DATASET,
    compute_micro_metrics,
    extract_context_evidence,
)
from app.services.skills import extract_skills

client = TestClient(app)


def test_negation_and_future_intent_example() -> None:
    sample = (
        "I have never worked with Python. I have professional experience with "
        "SQL and Excel. I am interested in learning AWS next year."
    )
    baseline = extract_skills(sample)
    assert set(baseline) == {"python", "sql", "excel", "aws"}

    context_skills, evidence = extract_context_evidence(sample)
    assert context_skills == ["sql", "excel"]
    labels = {e.skill: e.label for e in evidence}
    assert labels["python"] == "negated"
    assert labels["aws"] == "mention_only"
    assert labels["sql"] == "practical_experience"
    assert labels["excel"] == "practical_experience"


def test_manual_micro_precision_recall_f1_math() -> None:
    # 3 TP, 1 FP, 2 FN -> P = 3/4 = 75.0%, R = 3/5 = 60.0%, F1 = 66.67%
    metrics = compute_micro_metrics("context_aware", tp=3, fp=1, fn=2)
    assert metrics.precision == 75.0
    assert metrics.recall == 60.0
    assert metrics.f1 == 66.67


def test_dataset_has_24_plus_examples_and_dev_heldout_split() -> None:
    assert len(SYNTHETIC_DATASET) >= 24
    dev = [c for c in SYNTHETIC_DATASET if c.split == "development"]
    held_out = [c for c in SYNTHETIC_DATASET if c.split == "held_out"]
    assert len(dev) >= 12
    assert len(held_out) >= 12


def test_evaluation_endpoint_returns_genuine_metrics_and_failures() -> None:
    resp = client.get("/evaluation/results")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_examples"] >= 24
    assert data["development_count"] + data["held_out_count"] == data["total_examples"]
    assert len(data["splits"]) == 3

    overall = data["splits"][0]
    assert overall["context_aware"]["f1"] > overall["baseline"]["f1"]
    # Genuine evaluation includes non-fabricated failure cases for rhetorical clauses
    assert len(data["failure_cases"]) >= 1
