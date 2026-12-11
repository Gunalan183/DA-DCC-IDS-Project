"""
Calibration + decision rule (paper §III-G / §IV-B).

Two temperature parameters:
  T_closed : fitted on closed-set validation NLL
  T_open   : fitted on open-set tuning NLL (known vs unknown energy/
             fused-score calibration)

Paper decision rule (TON_IoT):
  - OOD cut:        reject when fused OOD score s > tau_open  (0.588)
  - Risk optimum:   abstain when calibrated confidence < tau*  (0.4623)
  - else LABEL with argmax_k p(y=k|x)/tau_k class

We expose fit_temperature() (1-D NLL minimisation) and a DecisionEngine
that combines closed-set stack probs + fused OOD score.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

TAU_OPEN = 0.588        # paper OOD rejection threshold
TAU_STAR = 0.4623       # paper selective-risk threshold
MODELS_DIR = Path("models/research")


def fit_temperature(probs: np.ndarray, y: np.ndarray,
                    classes: np.ndarray) -> float:
    """
    1-D temperature scaling: minimise NLL of softmax(logits/T).
    `probs` are model probabilities aligned to `classes`; y are class ids.
    Returns T* (>0).
    """
    probs = np.clip(np.asarray(probs, dtype=float), 1e-12, 1.0)
    logits = np.log(probs)
    y_idx = np.array([list(classes).index(c) for c in y])

    def nll(T):
        z = logits / T
        z = z - z.max(axis=1, keepdims=True)
        logZ = np.log(np.exp(z).sum(axis=1, keepdims=True))
        ll = z - logZ
        return -ll[np.arange(len(y_idx)), y_idx].mean()

    res = minimize_scalar(nll, bounds=(0.05, 20.0), method="bounded")
    return float(res.x)


def apply_temperature(probs: np.ndarray, T: float) -> np.ndarray:
    """Return temperature-scaled probabilities (rows sum to 1)."""
    logits = np.log(np.clip(probs, 1e-12, 1.0)) / T
    logits -= logits.max(axis=1, keepdims=True)
    e = np.exp(logits)
    return e / e.sum(axis=1, keepdims=True)


class CalibratedScorer:
    """Wraps temperature scaling for both tracks."""

    def __init__(self):
        self.t_closed = 1.0
        self.t_open = 1.0

    def fit_closed(self, probs: np.ndarray, y: np.ndarray, classes: np.ndarray):
        self.t_closed = fit_temperature(probs, y, classes)
        return self

    def fit_open(self, scores_known: np.ndarray, scores_unknown: np.ndarray):
        """
        Open-set temperature: scale fused OOD scores so known/unknown
        separation is calibrated. We fit T on a logistic surrogate:
        p_ood = sigmoid((s - m)/T) minimising log-loss with labels
        (known=0, unknown=1). `scores_*` are fused OOD scores.
        """
        from scipy.optimize import minimize_scalar
        from scipy.special import expit

        s = np.concatenate([scores_known, scores_unknown])
        y = np.concatenate([np.zeros(len(scores_known)), np.ones(len(scores_unknown))])

        def loss(T):
            p = np.clip(expit((s - 0.5) / max(T, 1e-3)), 1e-9, 1 - 1e-9)
            return -(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()

        res = minimize_scalar(loss, bounds=(1e-3, 10.0), method="bounded")
        self.t_open = float(res.x)
        return self

    def save(self, directory: str = "models/research"):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "calibration.json", "w") as f:
            json.dump({"t_closed": self.t_closed, "t_open": self.t_open,
                       "tau_open": TAU_OPEN, "tau_star": TAU_STAR}, f, indent=2)

    @classmethod
    def load(cls, directory: str = "models/research") -> "CalibratedScorer":
        path = Path(directory) / "calibration.json"
        c = cls()
        if path.exists():
            with open(path) as f:
                d = json.load(f)
            c.t_closed = d.get("t_closed", 1.0)
            c.t_open = d.get("t_open", 1.0)
        return c


class DecisionEngineV2:
    """
    Paper decision rule combining:
      - closed-set stacked probs (temperature-calibrated)
      - fused OOD score from OoDFusion
    Outputs: LABEL / ABSTAIN / REJECT per row.
    """

    def __init__(self, classes: np.ndarray, tau: np.ndarray,
                 cal: CalibratedScorer,
                 tau_open: float = TAU_OPEN, tau_star: float = TAU_STAR):
        self.classes = np.asarray(classes)
        self.class_names = {int(c): n for c, n in
                            zip(self.classes, self.classes)}  # ids; names resolved upstream
        self.tau = np.asarray(tau)
        self.cal = cal
        self.tau_open = tau_open
        self.tau_star = tau_star

    def decide(self, probs_raw: np.ndarray, ood_scores: np.ndarray):
        """
        probs_raw: (n,K) closed-set probabilities (uncalibrated)
        ood_scores: (n,) fused OOD scores in [0,1]
        Returns (decisions, labels, confidences)
        """
        probs = apply_temperature(probs_raw, self.cal.t_closed)
        # Paper class decision: argmax p/tau
        score = probs / self.tau[None, :]
        best = np.argmax(score, axis=1)
        labels = self.classes[best]
        conf = probs[np.arange(len(probs)), best]

        decisions = np.where(
            ood_scores > self.tau_open, "REJECT",
            np.where(conf < self.tau_star, "ABSTAIN", "LABEL"),
        )
        return decisions, labels, conf
