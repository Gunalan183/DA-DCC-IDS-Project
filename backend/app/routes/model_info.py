"""Model info and evaluation metrics endpoints."""

import json
from pathlib import Path

from fastapi import APIRouter

from backend.app import state
from backend.app.config import BASE_DIR
from backend.app.schemas import MetricsResponse, ModelInfo

router = APIRouter()

REPORT_DIR = BASE_DIR / "reports" / "evaluation"


def _read_json(path: Path):
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


@router.get("/info", response_model=ModelInfo)
def model_info() -> ModelInfo:
    engine = state.get_engine()
    pp = state.get_preprocessor()

    classes = {
        str(k): v
        for k, v in {
            0: "normal", 1: "backdoor", 2: "injection", 3: "password",
            4: "ddos", 5: "ransomware", 6: "dos",
        }.items()
    }
    return ModelInfo(
        model_type="LightGBM + 3-signal OOD (MSP/Mahalanobis/KNN) + 3-way decision",
        n_features=len(pp.feature_names),
        classes=classes,
        thresholds={
            "ood_threshold": float(engine.ood_threshold),
            "confidence_threshold": float(engine.confidence_threshold),
        },
        trained_on="TON_IoT train_test_network.csv (136k known-class train)",
    )


@router.get("/metrics", response_model=MetricsResponse)
def model_metrics() -> MetricsResponse:
    classification = _read_json(REPORT_DIR / "metrics.json") or {}
    ood = _read_json(REPORT_DIR / "ood_metrics.json") or {}
    decision = _read_json(REPORT_DIR / "decision_metrics.json") or {}
    return MetricsResponse(
        classification=classification,
        ood=ood,
        decision=decision,
    )
