"""Unit tests for the three-way DecisionEngine (uses real model artifacts)."""

import numpy as np
import pandas as pd
import pytest

from backend.ml.decision_engine import (
    DECISION_ABSTAIN,
    DECISION_LABEL,
    DECISION_REJECT,
    DecisionEngine,
)
from backend.ml.model import CLASS_NAMES, LightGBMAttackClassifier
from backend.ml.ood_detector import OODDetector

MODEL_DIR = "backend/models"
DATA_DIR = "dataset/processed"


@pytest.fixture(scope="module")
def engine() -> DecisionEngine:
    clf = LightGBMAttackClassifier.load(f"{MODEL_DIR}/lgbm_classifier.pkl")
    det = OODDetector.load(MODEL_DIR)
    return DecisionEngine(classifier=clf, ood_detector=det)


@pytest.fixture(scope="module")
def known_features() -> pd.DataFrame:
    df = pd.read_parquet(f"{DATA_DIR}/known_test.parquet")
    return df.drop(columns=["attack_class"]).head(200)


@pytest.fixture(scope="module")
def unknown_features() -> pd.DataFrame:
    df = pd.read_parquet(f"{DATA_DIR}/unknown_test.parquet")
    return df.drop(columns=["attack_class"]).head(200)


def test_decide_output_schema(engine, known_features):
    res = engine.decide(known_features)
    expected = {
        "attack_class", "attack_name", "confidence",
        "ood_score", "decision", "reason",
    }
    assert expected.issubset(res.columns)
    assert len(res) == len(known_features)


def test_decision_values_valid(engine, known_features):
    res = engine.decide(known_features)
    assert set(res["decision"].unique()) <= {DECISION_LABEL, DECISION_ABSTAIN, DECISION_REJECT}


def test_scores_in_range(engine, known_features):
    res = engine.decide(known_features)
    assert res["confidence"].between(0, 1).all()
    assert res["ood_score"].between(0, 1).all()


def test_attack_names_valid(engine, known_features):
    res = engine.decide(known_features)
    valid = set(CLASS_NAMES.values())
    assert set(res["attack_name"]).issubset(valid)


def test_unknown_samples_reject_more_than_known(engine, known_features, unknown_features):
    known_res = engine.decide(known_features)
    unknown_res = engine.decide(unknown_features)
    known_reject = (known_res["decision"] == DECISION_REJECT).mean()
    unknown_reject = (unknown_res["decision"] == DECISION_REJECT).mean()
    # On this 200-row sample, unknown rejection should clearly exceed known
    assert unknown_reject > known_reject


def test_reject_implies_low_ood_score(engine, known_features):
    res = engine.decide(known_features)
    rejects = res[res["decision"] == DECISION_REJECT]
    if len(rejects):
        assert (rejects["ood_score"] < engine.ood_threshold).all()


def test_label_implies_high_scores(engine, known_features):
    res = engine.decide(known_features)
    labels = res[res["decision"] == DECISION_LABEL]
    if len(labels):
        assert (labels["ood_score"] >= engine.ood_threshold).all()
        assert (labels["confidence"] >= engine.confidence_threshold).all()
