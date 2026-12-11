"""
Scaling (P7): StandardScaler fit ONLY on the training partition.
Categorical columns are ordinal-encoded (fit on train) so all three
boosters receive numeric input.
"""

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import OrdinalEncoder, StandardScaler


class FeatureScaler:
    """
    Fits StandardScaler on numeric columns and OrdinalEncoder on
    categorical columns using training data only.
    """

    def __init__(self):
        self.scaler = StandardScaler()
        self.encoder = OrdinalEncoder(
            handle_unknown="use_encoded_value",
            unknown_value=-1,
            encoded_missing_value=-2,
        )
        self.numeric_cols: list = []
        self.categorical_cols: list = []
        self._fitted = False

    def fit(self, df: pd.DataFrame, feature_cols: list) -> "FeatureScaler":
        X = df[feature_cols]
        self.numeric_cols = X.select_dtypes(include=[np.number]).columns.tolist()
        self.categorical_cols = [c for c in feature_cols if c not in self.numeric_cols]
        if self.numeric_cols:
            self.scaler.fit(X[self.numeric_cols])
        if self.categorical_cols:
            self.encoder.fit(X[self.categorical_cols].astype(str))
        self._fitted = True
        return self

    def transform(self, df: pd.DataFrame, feature_cols: list) -> pd.DataFrame:
        if not self._fitted:
            raise RuntimeError("Scaler not fitted")
        out = df.copy()
        if self.numeric_cols:
            out = out.astype({c: "float64" for c in self.numeric_cols})
            out[self.numeric_cols] = self.scaler.transform(out[self.numeric_cols])
        if self.categorical_cols:
            # ArrowDtype 'str' columns reject numeric assignment
            out = out.astype({c: "object" for c in self.categorical_cols})
            enc = self.encoder.transform(out[self.categorical_cols].astype(str))
            for j, c in enumerate(self.categorical_cols):
                out[c] = enc[:, j].astype(float)
        return out[feature_cols]

    def save(self, path: str):
        joblib.dump(self, path)

    @classmethod
    def load(cls, path: str) -> "FeatureScaler":
        return joblib.load(path)
