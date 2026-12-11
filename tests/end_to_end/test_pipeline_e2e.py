"""End-to-end pipeline test: raw CSV -> preprocess -> classify -> OOD ->
decide, verifying the full offline chain produces sane results."""

import pandas as pd
import pytest

from backend.ml.decision_engine import DECISION_LABEL, DECISION_REJECT, DecisionEngine
from backend.ml.model import CLASS_NAMES, LightGBMAttackClassifier
from backend.ml.ood_detector import OODDetector
from backend.ml.preprocessor import TrafficPreprocessor

MODEL_DIR = "backend/models"


@pytest.fixture(scope="module")
def pipeline():
    pp = TrafficPreprocessor.load(f"{MODEL_DIR}/preprocessor.pkl")
    clf = LightGBMAttackClassifier.load(f"{MODEL_DIR}/lgbm_classifier.pkl")
    det = OODDetector.load(MODEL_DIR)
    engine = DecisionEngine(classifier=clf, ood_detector=det)
    return pp, clf, det, engine


def test_raw_csv_to_decision(pipeline):
    """A raw TON_IoT CSV slice must flow through every stage."""
    pp, clf, det, engine = pipeline

    # Raw rows with labels (known + unknown mix)
    raw = pd.read_csv("train_test_network.csv", nrows=500)
    known_mask = raw["type"].isin(
        ["normal", "backdoor", "injection", "password", "ddos", "ransomware", "dos"]
    )
    features_raw = raw.drop(columns=["label", "type"])

    X = pp.transform(features_raw)
    assert X.shape[1] == 40
    assert not X.isnull().any().any()

    result = engine.decide(X)
    assert len(result) == len(raw)
    assert set(result["decision"]).issubset(
        {DECISION_LABEL, "ABSTAIN", DECISION_REJECT}
    )
    assert result["ood_score"].between(0, 1).all()

    # Known rows should mostly LABEL; unknown rows (if any in slice) REJECT more
    known_decisions = result.loc[known_mask.values, "decision"]
    label_rate = (known_decisions == DECISION_LABEL).mean()
    assert label_rate > 0.5, f"Known label rate too low: {label_rate}"


def test_classifier_accuracy_on_known_test(pipeline):
    """Spot-check classifier accuracy on held-out known data."""
    _, clf, _, _ = pipeline
    df = pd.read_parquet("dataset/processed/known_test.parquet").sample(
        n=2000, random_state=0
    )
    X = df.drop(columns=["attack_class"])
    y = df["attack_class"]
    acc = (clf.predict(X) == y.to_numpy()).mean()
    assert acc > 0.95


def test_ood_separates_known_from_unknown(pipeline):
    """AUROC on a sample should remain high."""
    from sklearn.metrics import roc_auc_score

    _, clf, _, engine = pipeline
    known = pd.read_parquet("dataset/processed/known_test.parquet").sample(
        n=2000, random_state=1
    ).drop(columns=["attack_class"])
    unknown = pd.read_parquet("dataset/processed/unknown_test.parquet").sample(
        n=2000, random_state=1
    ).drop(columns=["attack_class"])

    s_known = engine.ood_detector.score(known, classifier=clf)
    s_unknown = engine.ood_detector.score(unknown, classifier=clf)
    y = [1] * len(s_known) + [0] * len(s_unknown)
    scores = list(s_known) + list(s_unknown)
    assert roc_auc_score(y, scores) > 0.9
