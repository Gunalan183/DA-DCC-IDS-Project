"""
Open-set backbone (paper §III-D / §IV-A Layers 6–7).

Stage A: multiclass LightGBM on the 52-feature open-set pool.
Stage B: leaf-index embeddings — for T sampled trees, each row's leaf
id becomes a one-hot block; the resulting sparse (n, ~T*max_leaves)
matrix is compressed by TruncatedSVD to d'=150 dimensions.

Paper numbers (TON_IoT): ~2100-tree ensemble, T=300 sampled trees,
~16k sparse columns, SVD d'=150 (explained variance ~0.896).
We use n_estimators=1000 / T=300 as a compute-feasible analogue and
report the realised dimensions honestly.
"""

import json
from pathlib import Path

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD

N_ESTIMATORS = 1000
N_LEAF_TREES = 300          # T sampled trees for embeddings
SVD_DIM = 150               # d'
MAX_LEAVES = 63             # num_leaves of the LGBM config
RANDOM_STATE = 42
MODELS_DIR = Path("models/research")


def _make_lgbm(seed=RANDOM_STATE):
    return lgb.LGBMClassifier(
        n_estimators=N_ESTIMATORS,
        learning_rate=0.05,
        num_leaves=MAX_LEAVES,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=seed,
        n_jobs=-1,
        verbose=-1,
    )


class OpenSetBackbone:
    """Fitted LGBM + leaf-embedding SVD pipeline."""

    def __init__(self, classes: np.ndarray):
        self.classes = np.asarray(classes)
        self.clf = None
        self.svd = None
        self.tree_indices = None       # which booster trees were sampled
        self.n_trees_used = 0
        self.explained_variance = None
        self.svd_input_dim = None

    # ---------------- training ----------------
    def fit(self, X_train: pd.DataFrame, y_train: np.ndarray,
            sample_weight=None):
        X_train = X_train.reset_index(drop=True)
        y_train = np.asarray(y_train)

        self.clf = _make_lgbm()
        self.clf.fit(X_train, y_train, sample_weight=sample_weight)
        booster = self.clf.booster_
        n_trees = booster.num_trees()
        self.n_trees_used = n_trees

        # Sample T trees evenly across the ensemble
        T = min(N_LEAF_TREES, n_trees)
        self.tree_indices = np.linspace(0, n_trees - 1, T).astype(int)
        self.tree_indices = np.unique(self.tree_indices)
        T = len(self.tree_indices)

        # Leaf-index sparse matrix on train
        L = self._leaf_matrix(X_train)
        self.svd_input_dim = L.shape[1]

        self.svd = TruncatedSVD(n_components=min(SVD_DIM, L.shape[1] - 1),
                                random_state=RANDOM_STATE)
        self.svd.fit(L)
        self.explained_variance = float(self.svd.explained_variance_ratio_.sum())
        print(f"  backbone: {n_trees} trees, T={T} sampled, "
              f"leaf cols={L.shape[1]}, SVD d'={self.svd.n_components_}, "
              f"var={self.explained_variance:.3f}")
        return self

    # ---------------- embeddings ----------------
    def _leaf_matrix(self, X: pd.DataFrame) -> sparse.csr_matrix:
        """One-hot leaf-id matrix over sampled trees: (n, T*max_leaf_id)."""
        X = X.reset_index(drop=True)
        n = len(X)
        booster = self.clf.booster_
        T = len(self.tree_indices)
        # Predict leaf index per tree: (n, n_trees_total) -> keep sampled
        leaf_all = booster.predict(X, pred_leaf=True)  # (n, n_trees)
        leaf = leaf_all[:, self.tree_indices]          # (n, T)

        # Column layout: block t occupies [t*stride, (t+1)*stride)
        stride = int(leaf.max()) + 1
        stride = max(stride, 1)
        rows = np.repeat(np.arange(n), T)
        cols = (np.arange(T)[None, :] * stride + leaf).ravel()
        data = np.ones(n * T, dtype=np.float32)
        return sparse.csr_matrix((data, (rows, cols)),
                                 shape=(n, T * stride), dtype=np.float32)

    def leaf_embeddings(self, X: pd.DataFrame) -> np.ndarray:
        """SVD-compressed leaf embeddings, (n, d')."""
        L = self._leaf_matrix(X)
        return self.svd.transform(L)

    def probs(self, X: pd.DataFrame) -> np.ndarray:
        """Class probabilities aligned to self.classes."""
        p = self.clf.predict_proba(X.reset_index(drop=True))
        src = list(self.clf.classes_)
        out = np.zeros((len(X), len(self.classes)))
        for j, c in enumerate(self.classes):
            if c in src:
                out[:, j] = p[:, src.index(c)]
        return out

    # ---------------- persistence ----------------
    def save(self, directory: str = "models/research"):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        payload = {
            "classes": self.classes.tolist(),
            "clf": self.clf,
            "svd": self.svd,
            "tree_indices": self.tree_indices,
            "svd_input_dim": self.svd_input_dim,
            "explained_variance": self.explained_variance,
        }
        joblib.dump(payload, out / "open_set_backbone.pkl")
        with open(out / "open_set_backbone.json", "w") as f:
            json.dump(
                {
                    "n_trees": int(self.n_trees_used),
                    "n_leaf_trees": int(len(self.tree_indices)),
                    "svd_input_dim": int(self.svd_input_dim),
                    "svd_dim": int(self.svd.n_components_),
                    "explained_variance": self.explained_variance,
                    "classes": self.classes.tolist(),
                }, f, indent=2,
            )

    @classmethod
    def load(cls, directory: str = "models/research") -> "OpenSetBackbone":
        payload = joblib.load(Path(directory) / "open_set_backbone.pkl")
        b = cls(np.array(payload["classes"]))
        b.clf = payload["clf"]
        b.svd = payload["svd"]
        b.tree_indices = payload["tree_indices"]
        b.svd_input_dim = payload.get("svd_input_dim")
        b.explained_variance = payload.get("explained_variance")
        b.n_trees_used = b.clf.booster_.num_trees()
        return b
