"""
Seven OOD signals (paper §III-E / Table 7).

All scores are oriented so that HIGHER = more likely OOD:

  s_msp      Cprob   : -max_c p(y=c|x)                    (max-prob deficit)
  s_cmaha    DeviceMah: min_d Mahalanobis_d(leaf-SVD)    (per-device Gaussian)
  s_energy   Energy  : -T*logsumexp(logits/T), T=1       (logit energy)
  s_knn      KNN     : distance to k-th neighbour (k=50) on L2-normalised leaf emb.
  s_rawmaha  RawMah  : min_d Mahalanobis_d(SVD50(raw feats))
  s_classmaha ClassMah: Mahalanobis to predicted-class Gaussian on leaf-SVD
  s_vim      ViM     : residual norm outside top-D=50 PCA subspace of leaf emb.

Fit uses TRAIN-known rows only. Device labels come from meta (for now a
single 'unknown_all' device until per-device CSVs arrive — the machinery
is fully general).
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA, TruncatedSVD
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import normalize
from scipy.special import logsumexp

KNN_K = 50
VIM_DIM = 50
RAW_SVD_DIM = 50
EPS = 1e-3
MODELS_DIR = Path("models/research")

SIGNAL_NAMES = [
    "msp", "cmaha", "energy", "knn", "rawmaha", "classmaha", "vim",
]


class _Gaussian:
    """Mean + shrunk-precision Mahalanobis model for one partition."""

    def __init__(self, eps: float = EPS):
        self.eps = eps
        self.mean = None
        self.precision = None

    def fit(self, X: np.ndarray):
        self.mean = X.mean(axis=0)
        C = np.cov(X, rowvar=False)
        C = np.atleast_2d(C)
        # Shrinkage regularisation (paper eps=1e-3 on diagonal)
        C += self.eps * np.eye(C.shape[0])
        self.precision = np.linalg.pinv(C)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        D = X - self.mean[None, :]
        return np.einsum("ij,jk,ik->i", D, self.precision, D)


class OODScorer:
    """Fits all seven signal references on known-train data."""

    def __init__(self):
        self.device_gaussians = {}     # device -> _Gaussian on leaf-SVD
        self.class_gaussians = {}       # class  -> _Gaussian on leaf-SVD
        self.raw_device_gaussians = {}  # device -> _Gaussian on raw-SVD50
        self.raw_svd = None
        self.vim_pca = None             # PCA on leaf embeddings
        self.knn_index = None           # NearestNeighbors on normalised leaf emb.
        self.classes = None
        self.fitted = False

    # ---------------- fitting ----------------
    def fit(self, backbone, X_train: pd.DataFrame, y_train: np.ndarray,
            devices_train: np.ndarray):
        """X_train: scaled 52-feat open-set matrix (train-known only)."""
        X_train = X_train.reset_index(drop=True)
        y_train = np.asarray(y_train)
        devices_train = np.asarray(devices_train).astype(str)
        self.classes = backbone.classes

        leaf = backbone.leaf_embeddings(X_train)   # (n, d'=150)
        probs = backbone.probs(X_train)

        # --- Device Mahalanobis (min over devices) on leaf-SVD ---
        for dev in np.unique(devices_train):
            m = devices_train == dev
            if m.sum() > leaf.shape[1] + 5:
                self.device_gaussians[dev] = _Gaussian().fit(leaf[m])
        if not self.device_gaussians:  # degenerate fallback: pooled
            self.device_gaussians["__all__"] = _Gaussian().fit(leaf)

        # --- Class Mahalanobis on leaf-SVD ---
        for c in np.unique(y_train):
            m = y_train == c
            if m.sum() > leaf.shape[1] + 5:
                self.class_gaussians[int(c)] = _Gaussian().fit(leaf[m])

        # --- Raw Mahalanobis: SVD50 of the (scaled) feature matrix ---
        self.raw_svd = TruncatedSVD(n_components=min(RAW_SVD_DIM, X_train.shape[1] - 1),
                                    random_state=42)
        raw_z = self.raw_svd.fit_transform(X_train)
        for dev in np.unique(devices_train):
            m = devices_train == dev
            if m.sum() > raw_z.shape[1] + 5:
                self.raw_device_gaussians[dev] = _Gaussian().fit(raw_z[m])
        if not self.raw_device_gaussians:
            self.raw_device_gaussians["__all__"] = _Gaussian().fit(raw_z)

        # --- ViM: PCA(D=50) on leaf embeddings; residual = off-subspace norm ---
        self.vim_pca = PCA(n_components=min(VIM_DIM, leaf.shape[1] - 1),
                           random_state=42)
        self.vim_pca.fit(leaf)

        # --- KNN reference: L2-normalised leaf embeddings ---
        leaf_norm = normalize(leaf, norm="l2")
        self.knn_index = NearestNeighbors(n_neighbors=min(KNN_K, len(leaf_norm)),
                                          algorithm="auto", n_jobs=-1)
        self.knn_index.fit(leaf_norm)

        # Store train probs stats not needed; signals are per-row.
        self.fitted = True
        print(f"  OOD refs: {len(self.device_gaussians)} device Gaussians, "
              f"{len(self.class_gaussians)} class Gaussians, "
              f"KNN k={min(KNN_K, len(leaf_norm))}")
        return self

    # ---------------- scoring ----------------
    def score(self, backbone, X: pd.DataFrame, devices: np.ndarray) -> pd.DataFrame:
        """Return DataFrame with one column per signal (higher = OOD)."""
        assert self.fitted, "OODScorer not fitted"
        X = X.reset_index(drop=True)
        devices = np.asarray(devices).astype(str)

        leaf = backbone.leaf_embeddings(X)
        probs = backbone.probs(X)                      # (n, K) aligned to classes
        logp = np.log(np.clip(probs, 1e-12, 1.0))

        n = len(X)
        out = pd.DataFrame(index=X.index)

        # 1) MSP: negative max probability
        out["msp"] = -probs.max(axis=1)

        # 2) Device Mahalanobis: min over device Gaussians
        d_scores = np.full(n, np.inf)
        for dev, g in self.device_gaussians.items():
            m = devices == dev if dev != "__all__" else np.ones(n, bool)
            if m.any():
                d_scores[m] = np.minimum(d_scores[m], g.score(leaf[m]))
        out["cmaha"] = np.where(np.isfinite(d_scores), d_scores, 0.0)

        # 3) Energy (T=1): -logsumexp(log p). Degenerate (~0) for
        #    probabilities summing to 1 — kept for fidelity; fusion
        #    weight is expected ~0 (matches paper Table 7).
        out["energy"] = -logsumexp(logp, axis=1)

        # 4) KNN distance to k-th neighbour on normalised leaf emb.
        leaf_norm = normalize(leaf, norm="l2")
        dists, _ = self.knn_index.kneighbors(leaf_norm)
        out["knn"] = dists[:, -1]

        # 5) Raw Mahalanobis on SVD50 of features, min over devices
        raw_z = self.raw_svd.transform(X)
        r_scores = np.full(n, np.inf)
        for dev, g in self.raw_device_gaussians.items():
            m = devices == dev if dev != "__all__" else np.ones(n, bool)
            if m.any():
                r_scores[m] = np.minimum(r_scores[m], g.score(raw_z[m]))
        out["rawmaha"] = np.where(np.isfinite(r_scores), r_scores, 0.0)

        # 6) Class Mahalanobis to predicted-class Gaussian
        pred_cls = self.classes[np.argmax(probs, axis=1)]
        c_scores = np.zeros(n)
        for c, g in self.class_gaussians.items():
            m = pred_cls == c
            if m.any():
                c_scores[m] = g.score(leaf[m])
        out["classmaha"] = c_scores

        # 7) ViM residual: norm outside top-D PCA subspace
        proj = self.vim_pca.transform(leaf)
        recon = self.vim_pca.inverse_transform(proj)
        out["vim"] = np.linalg.norm(leaf - recon, axis=1)

        return out[SIGNAL_NAMES]

    # ---------------- persistence ----------------
    def save(self, directory: str = "models/research"):
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "device_gaussians": self.device_gaussians,
                "class_gaussians": self.class_gaussians,
                "raw_device_gaussians": self.raw_device_gaussians,
                "raw_svd": self.raw_svd,
                "vim_pca": self.vim_pca,
                "knn_index": self.knn_index,
                "classes": self.classes,
            },
            out / "ood_scorer.pkl",
        )
        with open(out / "ood_scorer.json", "w") as f:
            json.dump(
                {"signals": SIGNAL_NAMES, "knn_k": KNN_K,
                 "vim_dim": VIM_DIM, "raw_svd_dim": RAW_SVD_DIM, "eps": EPS},
                f, indent=2)

    @classmethod
    def load(cls, directory: str = "models/research") -> "OODScorer":
        payload = joblib.load(Path(directory) / "ood_scorer.pkl")
        s = cls()
        s.device_gaussians = payload["device_gaussians"]
        s.class_gaussians = payload["class_gaussians"]
        s.raw_device_gaussians = payload["raw_device_gaussians"]
        s.raw_svd = payload["raw_svd"]
        s.vim_pca = payload["vim_pca"]
        s.knn_index = payload["knn_index"]
        s.classes = payload["classes"]
        s.fitted = True
        return s
