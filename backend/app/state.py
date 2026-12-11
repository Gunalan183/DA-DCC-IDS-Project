"""
Shared application state: loaded ML models.

Populated once at startup by the FastAPI lifespan handler.
"""

import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path so we can import from ml/
sys.path.insert(0, str(Path(__file__).parent.parent))

from ml.decision_engine import DecisionEngine
from ml.preprocessor import TrafficPreprocessor

# Loaded at application startup
engine: Optional[DecisionEngine] = None
preprocessor: Optional[TrafficPreprocessor] = None


def load_models() -> None:
    """Load preprocessor + decision engine (classifier + OOD detector)."""
    global engine, preprocessor

    from app.config import MODEL_DIR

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
