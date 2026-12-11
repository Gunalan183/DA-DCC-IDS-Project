"""
Simplified Open-Set (OOD) Detection for TON_IoT

Three signals combined into a single "known-ness" score in [0, 1]:
  1. MSP         - Maximum Softmax Probability from the classifier
  2. Mahalanobis - min distance to per-class Gaussians in feature space
  3. KNN         - distance to k-th nearest neighbor in the training set

Each raw signal is normalized to [0, 1] using percentile bounds (p1/p99)
estimated on the known-class training data, then averaged.
Higher score = more likely known/in-distribution; lower = likely unknown.
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf
from sklearn.neighbors import NearestNeighbors

logger = logging.getLogger(__name__)


class OODDetector:
    """
    Combines MSP, Mahalanobis, and KNN signals into an OOD score.

    Fit on known-class training features only.
    """

    def __init__(self, k: int = 5, reference_size: int = 15000, seed: int = 42):
        self.k = k
        self.reference_size = reference_size
        self.seed = seed

        self.feature_names: Optional[list] = None
        self.classes_: Optional[np.ndarray] = None

        # Per-class Gaussian parameters: class -> (mean, precision)
        self.class_params: Dict[int, Tuple[np.ndarray, np.ndarray]] = {}

        # KNN reference set
        self._reference: Optional[np.ndarray] = None
        self._nn: Optional[NearestNeighbors] = None

        # Percentile bounds (p1, p99) of each RAW signal on training data
        self.bounds: Dict[str, Tuple[float, float]] = {}

        self.threshold: Optional[float] = None
        self._fitted = False

    # ------------------------------------------------------------------
    # Fitting
    # ------------------------------------------------------------------
    def fit(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        classifier=None,
        calibrate_size: int = 20000,
    ) -> "OODDetector":
        """
        Fit Gaussian class parameters, KNN reference, and normalization
        bounds on known-class training data.

        Args:
            X_train:        preprocessed features (known classes only)
            y_train:        integer class labels
            classifier:     fitted LightGBMAttackClassifier for MSP signal
            calibrate_size: subsample used to estimate signal bounds
        """
        self.feature_names = list(X_train.columns)
        self.classes_ = np.sort(y_train.unique())
        X_np = X_train.to_numpy(dtype=np.float32)
        y_np = y_train.to_numpy()

        # --- Per-class Gaussians (Ledoit-Wolf for stable covariance) ---
        logger.info("Fitting per-class Gaussians (%d classes)...", len(self.classes_))
        for cls in self.classes_:
            Xc = X_np[y_np == cls]
            mean = Xc.mean(axis=0)
            lw = LedoitWolf().fit(Xc)
            self.class_params[int(cls)] = (
                mean.astype(np.float32),
                lw.precision_.astype(np.float32),
            )

        # --- KNN reference (random subsample for speed/memory) ---
        rng = np.random.default_rng(self.seed)
        ref_idx = rng.choice(len(X_np), size=min(self.reference_size, len(X_np)), replace=False)
        self._reference = X_np[ref_idx]
        self._nn = NearestNeighbors(n_neighbors=self.k + 1, algorithm="auto", n_jobs=-1)
        self._nn.fit(self._reference)
        logger.info("KNN reference set: %d samples, k=%d", len(self._reference), self.k)

        # --- Calibration subsample: percentile bounds of RAW signals ---
        cal_idx = rng.choice(len(X_np), size=min(calibrate_size, len(X_np)), replace=False)
        X_cal = pd.DataFrame(X_np[cal_idx], columns=self.feature_names)

        if classifier is not None:
            msp_cal = self._msp_raw(X_cal, classifier)
            self.bounds["msp"] = (
                float(np.percentile(msp_cal, 1)),
                float(np.percentile(msp_cal, 99)),
            )
        self.bounds["mahalanobis"] = self._percentile_bounds(self._mahalanobis_raw(X_cal))
        self.bounds["knn"] = self._percentile_bounds(self._knn_raw(X_cal))
        logger.info("Signal bounds (p1, p99): %s", self.bounds)

        self._fitted = True
        return self

    # ------------------------------------------------------------------
    # Raw signals
    # ------------------------------------------------------------------
    def _msp_raw(self, X: pd.DataFrame, classifier) -> np.ndarray:
        """Maximum softmax probability (higher = more known)."""
        if classifier is None:
            raise RuntimeError("Classifier required for MSP signal")
        return classifier.predict_proba(X).max(axis=1)

    def _mahalanobis_raw(self, X: pd.DataFrame) -> np.ndarray:
        """Min Mahalanobis distance to any class Gaussian (lower = more known)."""
        X_np = X.to_numpy(dtype=np.float32)
        dists = np.full(len(X_np), np.inf, dtype=np.float64)

        for mean, precision in self.class_params.values():
            diff = X_np - mean
            d2 = np.einsum("ij,jk,ik->i", diff, precision, diff)
            dists = np.minimum(dists, d2)

        return np.sqrt(np.maximum(dists, 0.0))

    def _knn_raw(self, X: pd.DataFrame) -> np.ndarray:
        """Distance to k-th nearest neighbor (lower = more known)."""
        X_np = X.to_numpy(dtype=np.float32)
        dists, _ = self._nn.kneighbors(X_np)
        return dists[:, -1]

    # ------------------------------------------------------------------
    # Normalization
    # ------------------------------------------------------------------
    @staticmethod
    def _percentile_bounds(values: np.ndarray) -> Tuple[float, float]:
        return float(np.percentile(values, 1)), float(np.percentile(values, 99))

    @staticmethod
    def _minmax_to_score(values: np.ndarray, lo: float, hi: float) -> np.ndarray:
        """Map value -> [0,1]; higher raw value -> lower score for distances."""
        if hi <= lo:
            return np.clip(1.0 - values, 0.0, 1.0)
        return np.clip((values - lo) / (hi - lo), 0.0, 1.0)

    @staticmethod
    def _max_to_score(values: np.ndarray, lo: float, hi: float) -> np.ndarray:
        """Map value -> [0,1]; higher raw value -> higher score (MSP)."""
        if hi <= lo:
            return np.clip(values, 0.0, 1.0)
        return np.clip((values - lo) / (hi - lo), 0.0, 1.0)

    # ------------------------------------------------------------------
    # Combined score
    # ------------------------------------------------------------------
    def score(
        self,
        X: pd.DataFrame,
        classifier=None,
        proba: Optional[np.ndarray] = None,
        return_components: bool = False,
    ):
        """
        Combined OOD known-ness score in [0,1] (higher = more known).

        Args:
            proba: optional precomputed class-probability matrix; avoids a
                   duplicate predict_proba call when the caller already has it.

        Returns scores, or (scores, components) if return_components=True.
        """
        self._check_fitted()
        X = X.reindex(columns=self.feature_names)

        signals = []
        comps = {}

        if (classifier is not None or proba is not None) and "msp" in self.bounds:
            lo, hi = self.bounds["msp"]
            msp_raw = (
                proba.max(axis=1)
                if proba is not None
                else self._msp_raw(X, classifier)
            )
            comps["msp"] = self._max_to_score(msp_raw, lo, hi)
            signals.append(comps["msp"])

        lo, hi = self.bounds["mahalanobis"]
        comps["mahalanobis"] = 1.0 - self._minmax_to_score(self._mahalanobis_raw(X), lo, hi)
        signals.append(comps["mahalanobis"])

        lo, hi = self.bounds["knn"]
        comps["knn"] = 1.0 - self._minmax_to_score(self._knn_raw(X), lo, hi)
        signals.append(comps["knn"])

        score = np.mean(signals, axis=0)
        if return_components:
            return score, comps
        return score

    # ------------------------------------------------------------------
    # Threshold calibration
    # ------------------------------------------------------------------
    def calibrate_threshold(
        self,
        X_known: pd.DataFrame,
        classifier=None,
        target_known_rate: float = 0.95,
    ) -> float:
        """
        Set threshold so ~target_known_rate of known samples score above it.
        """
        scores = self.score(X_known, classifier=classifier)
        self.threshold = float(np.percentile(scores, (1 - target_known_rate) * 100))
        logger.info(
            "Calibrated threshold=%.4f at known-rate=%.2f",
            self.threshold, target_known_rate,
        )
        return self.threshold

    def is_known(self, score: np.ndarray) -> np.ndarray:
        """Boolean mask: score >= threshold -> known."""
        if self.threshold is None:
            raise RuntimeError("Threshold not calibrated. Call calibrate_threshold() first.")
        return score >= self.threshold

    # ------------------------------------------------------------------
    def _check_fitted(self) -> None:
        if not self._fitted:
            raise RuntimeError("OODDetector not fitted. Call fit() first.")

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save(self, directory: str = "backend/models") -> Path:
        out_dir = Path(directory)
        out_dir.mkdir(parents=True, exist_ok=True)

        payload = {
            "feature_names": self.feature_names,
            "classes": self.classes_.tolist() if self.classes_ is not None else None,
            "class_params": {
                str(k): (v[0].tolist(), v[1].tolist())
                for k, v in self.class_params.items()
            },
            "bounds": self.bounds,
            "threshold": self.threshold,
            "k": self.k,
        }
        joblib.dump(payload, out_dir / "ood_params.pkl")
        np.save(out_dir / "ood_reference.npy", self._reference)

        with open(out_dir / "ood_config.json", "w") as f:
            json.dump(
                {"k": self.k, "threshold": self.threshold, "bounds": self.bounds},
                f,
                indent=2,
            )
        logger.info("Saved OOD artifacts to %s", out_dir)
        return out_dir

    @classmethod
    def load(cls, directory: str = "backend/models") -> "OODDetector":
        out_dir = Path(directory)
        payload = joblib.load(out_dir / "ood_params.pkl")

        det = cls(k=payload["k"])
        det.feature_names = payload["feature_names"]
        det.classes_ = np.array(payload["classes"]) if payload["classes"] else None
        det.class_params = {
            int(k): (np.array(v[0], dtype=np.float32), np.array(v[1], dtype=np.float32))
            for k, v in payload["class_params"].items()
        }
        det._reference = np.load(out_dir / "ood_reference.npy")
        det._nn = NearestNeighbors(n_neighbors=det.k + 1, algorithm="auto", n_jobs=-1)
        det._nn.fit(det._reference)
        det.bounds = payload["bounds"]
        det.threshold = payload["threshold"]
        det._fitted = True
        return det
