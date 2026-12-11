"""
Feature schema persistence: exact feature order, names, and
transformation parameters for each pipeline track.
"""

import json
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import pandas as pd


class FeatureSchema:
    """
    Records the exact column list and fitted parameters for one track
    (closed_set or open_set). Every model must consume this schema.
    """

    VERSION = "1.0"

    def __init__(self, track: str):
        assert track in ("closed_set", "open_set")
        self.track = track
        self.feature_names: List[str] = []
        self.params: Dict = {}
        self.version = self.VERSION

    def set_features(self, names: List[str]) -> "FeatureSchema":
        self.feature_names = list(names)
        return self

    def set_param(self, key: str, value) -> "FeatureSchema":
        self.params[key] = value
        return self

    def validate(self, df: pd.DataFrame) -> List[str]:
        """Return missing columns (empty list = valid)."""
        return [c for c in self.feature_names if c not in df.columns]

    def select(self, df: pd.DataFrame) -> pd.DataFrame:
        missing = self.validate(df)
        if missing:
            raise ValueError(f"Feature schema mismatch, missing: {missing[:10]}")
        return df[self.feature_names]

    def save(self, directory: str = "models/research") -> Path:
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        meta_path = out / f"{self.track}_schema.json"
        with open(meta_path, "w") as f:
            json.dump(
                {
                    "track": self.track,
                    "version": self.version,
                    "n_features": len(self.feature_names),
                    "feature_names": self.feature_names,
                    "params": {
                        k: (v if isinstance(v, (int, float, str, bool, list, dict, type(None))) else str(v))
                        for k, v in self.params.items()
                    },
                },
                f,
                indent=2,
            )
        return meta_path

    @classmethod
    def load(cls, track: str, directory: str = "models/research") -> "FeatureSchema":
        path = Path(directory) / f"{track}_schema.json"
        with open(path) as f:
            data = json.load(f)
        s = cls(track)
        s.feature_names = data["feature_names"]
        s.params = data.get("params", {})
        s.version = data.get("version", cls.VERSION)
        return s
