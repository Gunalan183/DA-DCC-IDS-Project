"""
Shared application state: loaded ML models.

Populated once at startup by the FastAPI lifespan handler.
"""

from typing import Optional

from backend.ml.decision_engine import DecisionEngine
from backend.ml.preprocessor import TrafficPreprocessor

# Loaded at application startup
engine: Optional[DecisionEngine] = None
preprocessor: Optional[TrafficPreprocessor] = None


def load_models() -> None:
    """Load preprocessor + decision engine (classifier + OOD detector)."""
    global engine, preprocessor

    from backend.app.config import MODEL_DIR

    preprocessor = TrafficPreprocessor.load(str(MODEL_DIR / "preprocessor.pkl"))
    engine = DecisionEngine.load(str(MODEL_DIR))


def get_engine() -> DecisionEngine:
    if engine is None:
        raise RuntimeError("Models not loaded. Is the app startup complete?")
    return engine


def get_preprocessor() -> TrafficPreprocessor:
    if preprocessor is None:
        raise RuntimeError("Preprocessor not loaded. Is the app startup complete?")
    return preprocessor
