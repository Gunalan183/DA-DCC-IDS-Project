"""
Three-Way Decision Engine for Trustworthy Open-Set IoT IDS

Combines the OOD detector and the LightGBM classifier to produce one of
three decisions per sample:

  LABEL   - confident prediction of a known class
  ABSTAIN - looks known (passes OOD check) but classification confidence
            is too low to trust
  REJECT  - OOD score below threshold; likely an unknown/unfamiliar attack

Logic:
  ood_score < ood_threshold      -> REJECT
  confidence  < conf_threshold   -> ABSTAIN
  otherwise                      -> LABEL (predicted class)
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

from backend.ml.model import CLASS_NAMES, LightGBMAttackClassifier
from backend.ml.ood_detector import OODDetector

logger = logging.getLogger(__name__)

DECISION_LABEL = "LABEL"
DECISION_ABSTAIN = "ABSTAIN"
DECISION_REJECT = "REJECT"


class DecisionEngine:
    """
    Three-way decision engine wrapping classifier + OOD detector.

    Args:
        classifier:          fitted LightGBMAttackClassifier
        ood_detector:        fitted OODDetector (with calibrated threshold)
        confidence_threshold: min max-probability to emit LABEL (default 0.5)
        ood_threshold:       override OOD threshold (default: detector's)
    """

    def __init__(
        self,
        classifier: LightGBMAttackClassifier,
        ood_detector: OODDetector,
        confidence_threshold: float = 0.5,
        ood_threshold: Optional[float] = None,
    ):
        self.classifier = classifier
        self.ood_detector = ood_detector
        self.confidence_threshold = float(confidence_threshold)
        self.ood_threshold = (
            float(ood_threshold)
            if ood_threshold is not None
            else ood_detector.threshold
        )
        if self.ood_threshold is None:
            raise ValueError("No OOD threshold available; calibrate the detector first.")

    # ------------------------------------------------------------------
    def decide(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        Produce a decision for every row of the feature matrix X.

        Returns a DataFrame with columns:
            attack_class, attack_name, confidence, ood_score, decision,
            reason
        """
        proba = self.classifier.predict_proba(X)
        pred_classes = self.classifier.classes_[proba.argmax(axis=1)]
        confidence = proba.max(axis=1)

        ood_score = self.ood_detector.score(
            X, classifier=self.classifier, proba=proba
        )

        decisions = np.empty(len(X), dtype=object)
        reasons = []

        for i in range(len(X)):
            cls = int(pred_classes[i])
            name = CLASS_NAMES.get(cls, f"class_{cls}")
            conf = float(confidence[i])
            ood = float(ood_score[i])

            if ood < self.ood_threshold:
                decisions[i] = DECISION_REJECT
                reasons.append(
                    f"OOD score {ood:.3f} below threshold {self.ood_threshold:.3f} "
                    f"- unfamiliar pattern, possible unknown attack"
                )
            elif conf < self.confidence_threshold:
                decisions[i] = DECISION_ABSTAIN
                reasons.append(
                    f"OOD score {ood:.3f} passed, but classification confidence "
                    f"{conf:.3f} below threshold {self.confidence_threshold:.3f} "
                    f"- uncertain between known classes"
                )
            else:
                decisions[i] = DECISION_LABEL
                reasons.append(
                    f"OOD score {ood:.3f} and confidence {conf:.3f} both above "
                    f"thresholds - predicted '{name}'"
                )

        return pd.DataFrame(
            {
                "attack_class": pred_classes.astype(int),
                "attack_name": [
                    CLASS_NAMES.get(int(c), f"class_{c}") for c in pred_classes
                ],
                "confidence": confidence,
                "ood_score": ood_score,
                "decision": decisions,
                "reason": reasons,
            },
            index=X.index,
        )

    # ------------------------------------------------------------------
    # Threshold calibration helpers
    # ------------------------------------------------------------------
    def calibrate_confidence_threshold(
        self,
        X_known: pd.DataFrame,
        target_label_rate: float = 0.90,
    ) -> float:
        """
        Pick a confidence threshold so ~target_label_rate of samples that
        PASS the OOD check get a LABEL decision.
        """
        proba = self.classifier.predict_proba(X_known)
        confidence = proba.max(axis=1)
        ood_score = self.ood_detector.score(X_known, classifier=self.classifier)
        passes_ood = ood_score >= self.ood_threshold

        if passes_ood.sum() == 0:
            raise RuntimeError("No known samples passed the OOD check")

        conf_pass = confidence[passes_ood]
        self.confidence_threshold = float(
            np.percentile(conf_pass, (1 - target_label_rate) * 100)
        )
        logger.info(
            "Calibrated confidence_threshold=%.4f at label-rate=%.2f",
            self.confidence_threshold, target_label_rate,
        )
        return self.confidence_threshold

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def save_config(self, path: str = "backend/models/decision_config.json") -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with open(out, "w") as f:
            json.dump(
                {
                    "confidence_threshold": self.confidence_threshold,
                    "ood_threshold": self.ood_threshold,
                },
                f,
                indent=2,
            )
        return out

    @classmethod
    def load(
        cls,
        model_dir: str = "backend/models",
        confidence_threshold: Optional[float] = None,
        ood_threshold: Optional[float] = None,
    ) -> "DecisionEngine":
        model_dir = Path(model_dir)
        cfg_path = model_dir / "decision_config.json"
        if cfg_path.exists():
            with open(cfg_path) as f:
                cfg = json.load(f)
            confidence_threshold = confidence_threshold or cfg.get("confidence_threshold")
            ood_threshold = ood_threshold or cfg.get("ood_threshold")

        classifier = LightGBMAttackClassifier.load(str(model_dir / "lgbm_classifier.pkl"))
        detector = OODDetector.load(str(model_dir))
        return cls(
            classifier=classifier,
            ood_detector=detector,
            confidence_threshold=confidence_threshold or 0.5,
            ood_threshold=ood_threshold,
        )
