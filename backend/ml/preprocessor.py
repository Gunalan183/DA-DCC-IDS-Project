"""
Data Preprocessing Pipeline for TON_IoT Network Traffic

Handles:
- Dropping identifier columns (IPs)
- Numeric features: median imputation + standard scaling
- Categorical features: missing-value fill + ordinal encoding
- Train/test split helpers and known/unknown class separation
"""

import json
import logging
from pathlib import Path
from typing import List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

logger = logging.getLogger(__name__)

# Columns that are identifiers or targets - never used as features
EXCLUDE_COLUMNS = {"label", "type", "attack_class", "src_ip", "dst_ip"}


class TrafficPreprocessor:
    """
    Preprocessor for TON_IoT-style network traffic CSVs.

    Numeric columns are median-imputed and standard-scaled.
    Categorical columns are filled with "missing" and ordinal-encoded
    (suitable for tree-based models like LightGBM and robust to
    unseen categories at inference time).
    """

    def __init__(self):
        self.numeric_features: List[str] = []
        self.categorical_features: List[str] = []
        self.feature_names: List[str] = []
        self._fitted = False

        self.numeric_pipeline = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )

        self.categorical_pipeline = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
                (
                    "encoder",
                    OrdinalEncoder(
                        handle_unknown="use_encoded_value",
                        unknown_value=-1,
                        encoded_missing_value=-2,
                    ),
                ),
            ]
        )

        self.preprocessor = ColumnTransformer(
            [
                ("num", self.numeric_pipeline, self.numeric_features),
                ("cat", self.categorical_pipeline, self.categorical_features),
            ],
            remainder="drop",
            verbose_feature_names_out=False,
        )

    # ------------------------------------------------------------------
    # Feature selection
    # ------------------------------------------------------------------
    def _select_features(self, df: pd.DataFrame) -> Tuple[List[str], List[str]]:
        feature_cols = [c for c in df.columns if c not in EXCLUDE_COLUMNS]
        numeric = df[feature_cols].select_dtypes(include=[np.number]).columns.tolist()
        categorical = [c for c in feature_cols if c not in numeric]
        return numeric, categorical

    # ------------------------------------------------------------------
    # Fit / transform
    # ------------------------------------------------------------------
    def fit(self, df: pd.DataFrame) -> "TrafficPreprocessor":
        """Fit the preprocessing pipelines on a training DataFrame."""
        self.numeric_features, self.categorical_features = self._select_features(df)
        self.feature_names = self.numeric_features + self.categorical_features

        # Rebuild ColumnTransformer with concrete column lists
        self.preprocessor = ColumnTransformer(
            [
                ("num", self.numeric_pipeline, self.numeric_features),
                ("cat", self.categorical_pipeline, self.categorical_features),
            ],
            remainder="drop",
            verbose_feature_names_out=False,
        )

        X = df[self.feature_names]
        self.preprocessor.fit(X)
        self._fitted = True

        logger.info(
            "Preprocessor fitted: %d numeric, %d categorical features",
            len(self.numeric_features),
            len(self.categorical_features),
        )
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Transform a DataFrame into a numeric feature matrix."""
        if not self._fitted:
            raise RuntimeError("Preprocessor not fitted. Call fit() first.")

        X = df.reindex(columns=self.feature_names)
        transformed = self.preprocessor.transform(X)
        return pd.DataFrame(
            transformed,
            columns=self.feature_names,
            index=df.index,
        )

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self, directory: str = "backend/models") -> Path:
        """Save fitted preprocessor and feature names to disk."""
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)

        joblib.dump(self, out_dir / "preprocessor.pkl")
        with open(out_dir / "feature_names.json", "w") as f:
            json.dump(
                {
                    "numeric_features": self.numeric_features,
                    "categorical_features": self.categorical_features,
                    "all_features": self.feature_names,
                },
                f,
                indent=2,
            )
        logger.info("Saved preprocessor to %s", out_dir)
        return out_dir

    @classmethod
    def load(cls, path: str = "backend/models/preprocessor.pkl") -> "TrafficPreprocessor":
        return joblib.load(path)
