"""
Closed-set stacked ensemble (paper §III-B / §IV-A Layer 5).

Architecture: LightGBM + XGBoost + CatBoost base learners ->
logistic-regression meta-learner trained on out-of-fold predicted
probabilities. Per-class decision thresholds tau_c fitted on the
validation partition (paper: argmax_k p(y=k|x)/tau_k).
"""

import json
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from catboost import CatBoostClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

N_BASE = 3
N_FOLDS = 5
RANDOM_STATE = 42
MODELS_DIR = Path("models/research")


def _lgbm(seed):
    return lgb.LGBMClassifier(
        n_estimators=500, learning_rate=0.05, num_leaves=63,
        subsample=0.8, colsample_bytree=0.8, random_state=seed,
        n_jobs=-1, verbose=-1,
    )


def _xgbm(seed):
    return xgb.XGBClassifier(
        n_estimators=400, learning_rate=0.05, max_depth=8,
        subsample=0.8, colsample_bytree=0.8, tree_method="hist",
        random_state=seed, n_jobs=-1, eval_metric="mlogloss",
    )


def _cb(seed):
    return CatBoostClassifier(
        iterations=400, learning_rate=0.05, depth=8,
        bootstrap_type="Bernoulli", subsample=0.8,
        random_seed=seed, verbose=False,
        allow_writing_files=False,
    )


def _base_learners(seed=RANDOM_STATE):
    return [_lgbm(seed), _xgbm(seed), _cb(seed)]


def _predict_proba_multi(clf, X: pd.DataFrame, classes: np.ndarray) -> np.ndarray:
    """Return (n, K) probs aligned to `classes` order."""
    p = clf.predict_proba(X)
    if hasattr(clf, "classes_"):
        order = np.argsort(clf.classes_)
        # Reindex columns to canonical class order
        cols = clf.classes_[order]
        out = np.zeros((len(X), len(classes)))
        for j, c in enumerate(classes):
            if c in cols:
                out[:, j] = p[:, list(cols).index(c)]
        return out
    return p


class ClosedSetStack:
    """Holds fitted base learners, meta-learner, and class thresholds."""

    def __init__(self, classes: np.ndarray):
        self.classes = np.asarray(classes)
        self.base_learners = []
        self.meta = None
        self.tau = np.ones(len(self.classes))
        self.temperature = 1.0

    # ---------- training ----------
    def fit(self, X_train, y_train, X_val=None, y_val=None, sample_weight=None):
        X_train = X_train.reset_index(drop=True)
        y_train = np.asarray(y_train)

        # Stage 1: OOF probabilities for meta-learner training
        from sklearn.base import clone

        oof = np.zeros((len(X_train), N_BASE, len(self.classes)))
        skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)
        for tr_i, va_i in skf.split(X_train, y_train):
            for m, proto in enumerate(_base_learners()):
                clf = clone(proto)
                sw = sample_weight[tr_i] if sample_weight is not None else None
                clf.fit(X_train.iloc[tr_i], y_train[tr_i], sample_weight=sw)
                oof[va_i, m] = _predict_proba_multi(clf, X_train.iloc[va_i], self.classes)

        # Stage 2: fit base learners on full train
        self.base_learners = []
        for m, proto in enumerate(_base_learners()):
            clf = clone(proto)
            sw = sample_weight if sample_weight is not None else None
            clf.fit(X_train, y_train, sample_weight=sw)
            self.base_learners.append(clf)

        # Meta-learner on stacked OOF probs: shape (n, M*K) -> flatten per learner
        M = len(self.base_learners)
        meta_X = np.concatenate(
            [oof[:, m, :] for m in range(M)], axis=1
        )
        self.meta = LogisticRegression(max_iter=1000, C=1.0, random_state=RANDOM_STATE)
        self.meta.fit(meta_X, y_train)

        # Per-class thresholds on validation (fallback: train OOF preds)
        if X_val is not None and y_val is not None:
            p_val = self.predict_proba(X_val.reset_index(drop=True))
            self._fit_thresholds(p_val, np.asarray(y_val))
        else:
            # Use OOF meta predictions as proxy
            meta_p = self.meta.predict_proba(meta_X)
            # align columns to classes
            self._fit_thresholds(_align_proba(self.meta.classes_, meta_p, self.classes), y_train)
        return self

    def _fit_thresholds(self, probs: np.ndarray, y: np.ndarray):
        """tau_c maximises per-class F1-ish margin on validation."""
        tau = np.ones(len(self.classes))
        for k in range(len(self.classes)):
            mask = y == self.classes[k]
            if mask.sum() == 0:
                continue
            pos = probs[mask, k]
            neg = probs[~mask, k]
            # Threshold candidates: quantiles of positive scores
            candidates = np.quantile(pos, np.linspace(0.05, 0.95, 19))
            best_f1, best_t = -1, 1.0
            for t in candidates:
                tp = (pos >= t).sum()
                fp = (neg >= t).sum()
                fn = (pos < t).sum()
                f1 = 2 * tp / max(2 * tp + fp + fn, 1)
                if f1 > best_f1:
                    best_f1, best_t = f1, float(t)
            tau[k] = max(best_t, 1e-6)
        self.tau = tau

    # ---------- inference ----------
    def base_probs(self, X: pd.DataFrame) -> np.ndarray:
        """(n, M, K) base-learner probabilities."""
        X = X.reset_index(drop=True)
        out = np.zeros((len(X), len(self.base_learners), len(self.classes)))
        for m, clf in enumerate(self.base_learners):
            out[:, m, :] = _predict_proba_multi(clf, X, self.classes)
        return out

    def stacked_probs(self, X: pd.DataFrame) -> np.ndarray:
        bp = self.base_probs(X)
        meta_X = np.concatenate([bp[:, m, :] for m in range(len(self.base_learners))], axis=1)
        p = self.meta.predict_proba(meta_X)
        return _align_proba(self.meta.classes_, p, self.classes)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.stacked_probs(X)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Paper decision: argmax_k p(y=k|x)/tau_k."""
        p = self.predict_proba(X)
        score = p / self.tau[None, :]
        return self.classes[np.argmax(score, axis=1)]

    # ---------- persistence ----------
    def save(self, directory: str = "models/research"):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        payload = {
            "classes": self.classes.tolist(),
            "tau": self.tau.tolist(),
            "temperature": self.temperature,
            "meta": self.meta,
            "base_learners": self.base_learners,
        }
        joblib.dump(payload, out / "closed_set_stack.pkl")
        with open(out / "closed_set_stack.json", "w") as f:
            json.dump(
                {
                    "n_base_learners": len(self.base_learners),
                    "classes": self.classes.tolist(),
                    "tau": self.tau.tolist(),
                    "temperature": self.temperature,
                },
                f, indent=2,
            )

    @classmethod
    def load(cls, directory: str = "models/research") -> "ClosedSetStack":
        payload = joblib.load(Path(directory) / "closed_set_stack.pkl")
        s = cls(np.array(payload["classes"]))
        s.tau = np.array(payload["tau"])
        s.temperature = payload.get("temperature", 1.0)
        s.meta = payload["meta"]
        s.base_learners = payload["base_learners"]
        return s


def _align_proba(src_classes: np.ndarray, probs: np.ndarray, dst_classes: np.ndarray) -> np.ndarray:
    """Reindex probability columns from src_classes order to dst_classes."""
    out = np.zeros((probs.shape[0], len(dst_classes)))
    src = list(src_classes)
    for j, c in enumerate(dst_classes):
        if c in src:
            out[:, j] = probs[:, src.index(c)]
    return out
