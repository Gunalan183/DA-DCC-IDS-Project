"""
OOD score fusion (paper §III-F / Table 7).

Weights are chance-corrected tuning AUROCs:
    a_j = AUROC of signal j on the tuning partition (known vs unknown)
    w_j = max(0, a_j - 0.5) / sum_j max(0, a_j - 0.5)

Each signal is min-max normalised to [0,1] using tuning-partition
statistics before fusion. The fused score is anchored:
    s_acc = max( w . s_norm ,  cmaha_norm )
so the device-aware Mahalanobis can veto a confident "known" verdict.
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

MODELS_DIR = Path("models/research")


class OoDFusion:
    def __init__(self, signal_names: list):
        self.signal_names = list(signal_names)
        self.weights = np.zeros(len(signal_names))
        self.aurcs = {}
        self.lo = np.zeros(len(signal_names))
        self.hi = np.ones(len(signal_names))
        self.fitted = False

    # ---------------- fitting ----------------
    def fit(self, sig_known: pd.DataFrame, sig_unknown: pd.DataFrame):
        """sig_*: DataFrames with signal columns; known=ID rows, unknown=OOD."""
        sig_known = sig_known[self.signal_names]
        sig_unknown = sig_unknown[self.signal_names]

        # Per-signal normalisation stats from tuning data (both classes)
        both = pd.concat([sig_known, sig_unknown], ignore_index=True)
        self.lo = both.min(axis=0).to_numpy()
        self.hi = (both.max(axis=0) - self.lo).to_numpy()
        self.hi = np.where(self.hi < 1e-12, 1.0, self.hi)

        # Chance-corrected AUROC weights
        y = np.concatenate([np.zeros(len(sig_known)), np.ones(len(sig_unknown))])
        w_raw = np.zeros(len(self.signal_names))
        for j, name in enumerate(self.signal_names):
            s = pd.concat([sig_known[name], sig_unknown[name]], ignore_index=True).to_numpy()
            try:
                a = roc_auc_score(y, s)
            except ValueError:
                a = 0.5
            self.aurcs[name] = float(a)
            w_raw[j] = max(0.0, a - 0.5)
        total = w_raw.sum()
        self.weights = w_raw / total if total > 0 else np.full(len(self.signal_names), 1 / len(self.signal_names))
        self.fitted = True

        print("  fusion weights (chance-corrected tuning AUROC):")
        for name, w, a in zip(self.signal_names, self.weights, [self.aurcs[n] for n in self.signal_names]):
            print(f"    {name:<10} w={w:.3f}  AUROC={a:.3f}")
        return self

    # ---------------- scoring ----------------
    def _norm(self, sig: pd.DataFrame) -> np.ndarray:
        X = sig[self.signal_names].to_numpy(dtype=float)
        return np.clip((X - self.lo[None, :]) / self.hi[None, :], 0.0, 1.0)

    def score(self, sig: pd.DataFrame) -> np.ndarray:
        """Anchored fused OOD score in [0,1]; higher = more OOD."""
        assert self.fitted
        S = self._norm(sig)
        fused = S @ self.weights
        # Anchor: device-aware Mahalanobis can only push score UP
        if "cmaha" in self.signal_names:
            j = self.signal_names.index("cmaha")
            fused = np.maximum(fused, S[:, j])
        return fused

    # ---------------- persistence ----------------
    def save(self, directory: str = "models/research"):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "signal_names": self.signal_names,
                "weights": self.weights,
                "aurcs": self.aurcs,
                "lo": self.lo,
                "hi": self.hi,
            },
            out / "ood_fusion.pkl",
        )
        with open(out / "ood_fusion.json", "w") as f:
            json.dump(
                {"signal_names": self.signal_names,
                 "weights": dict(zip(self.signal_names, self.weights.tolist())),
                 "aurcs": self.aurcs},
                f, indent=2)

    @classmethod
    def load(cls, directory: str = "models/research") -> "OoDFusion":
        payload = joblib.load(Path(directory) / "ood_fusion.pkl")
        f = cls(payload["signal_names"])
        f.weights = np.array(payload["weights"])
        f.aurcs = payload["aurcs"]
        f.lo = np.array(payload["lo"])
        f.hi = np.array(payload["hi"])
        f.fitted = True
        return f
