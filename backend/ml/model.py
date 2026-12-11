"""
LightGBM Classifier for known attack classes.

Wraps a LightGBM multiclass classifier with class-name mapping,
probability prediction, and joblib persistence.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier

logger = logging.getLogger(__name__)

# attack_class id -> human-readable name (known classes only, ids 0-6)
CLASS_NAMES = {
    0: "normal",
    1: "backdoor",
    2: "injection",
    3: "password",
    4: "ddos",
    5: "ransomware",
    6: "dos",
}


class LightGBMAttackClassifier:
    """
    LightGBM-based multiclass classifier for known TON_IoT attack classes.
    """

    def __init__(self, **kwargs):
        default_params = {
            "objective": "multiclass",
            "n_estimators": 300,
            "learning_rate": 0.1,
            "num_leaves": 63,
            "max_depth": -1,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "random_state": 42,
            "n_jobs": -1,
            "verbose": -1,
        }
        default_params.update(kwargs)
        self.model = LGBMClassifier(**default_params)
        self.classes_: Optional[np.ndarray] = None
        self._fitted = False

    # ------------------------------------------------------------------
    def fit(self, X: pd.DataFrame, y: pd.Series) -> "LightGBMAttackClassifier":
        """Train on feature matrix X and integer labels y."""
        self.model.fit(X, y)
        self.classes_ = self.model.classes_
        self._fitted = True
        logger.info("LightGBM fitted on %d samples, %d classes", len(X), len(self.classes_))
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Predict class ids."""
        self._check_fitted()
        return self.model.predict(X)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Predict class probabilities, shape (n_samples, n_classes)."""
        self._check_fitted()
        return self.model.predict_proba(X)

    def predict_with_names(self, X: pd.DataFrame) -> pd.DataFrame:
        """Return DataFrame with predicted class id and name."""
        preds = self.predict(X)
        return pd.DataFrame(
            {
                "attack_class": preds,
                "attack_name": [CLASS_NAMES.get(int(c), f"class_{c}") for c in preds],
            },
            index=X.index,
        )

    # ------------------------------------------------------------------
    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("Model not fitted. Call fit() first.")

    # ------------------------------------------------------------------
    def save(self, directory: str = "backend/models") -> Path:
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)

        joblib.dump(self, out_dir / "lgbm_classifier.pkl")
        with open(out_dir / "class_names.json", "w") as f:
            json.dump(CLASS_NAMES, f, indent=2)

        # Feature importances for later inspection
        importances = pd.DataFrame(
            {
                "feature": self.model.booster_.feature_name(),
                "importance": self.model.booster_.feature_importance(importance_type="gain"),
            }
        ).sort_values("importance", ascending=False)
        importances.to_csv(out_dir / "feature_importances.csv", index=False)

        logger.info("Saved model artifacts to %s", out_dir)
        return out_dir

    @classmethod
    def load(cls, path: str = "backend/models/lgbm_classifier.pkl") -> "LightGBMAttackClassifier":
        return joblib.load(path)
