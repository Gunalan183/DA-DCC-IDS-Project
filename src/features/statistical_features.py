"""
Row-wise statistical engineered features (paper §III-C3).

The paper appends, per row:
  - mean, std, max, min, range, coefficient of variation
  - top-variance z-scores
  - pairwise products of the top-5 variance columns
  - row entropy

We implement those operations over the numeric feature block.
Exact roster of the paper's 166/177 features is not enumerated in
the paper text; counts are reported honestly in the run log.
"""

import numpy as np
import pandas as pd


def _safe_div(a, b, eps=1e-9):
    return a / np.where(np.abs(b) < eps, np.nan, b)


def row_statistical_features(
    df: pd.DataFrame, numeric_cols: list, top_var_k: int = 5
) -> pd.DataFrame:
    """
    Compute per-row aggregate features over `numeric_cols`.

    The set of "top-variance" columns must be supplied by the caller
    (computed on TRAIN data only) via df.attrs["top_var_cols"].
    """
    X = df[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    out = pd.DataFrame(index=df.index)

    row_mean = X.mean(axis=1)
    row_std = X.std(axis=1).fillna(0.0)
    row_max = X.max(axis=1)
    row_min = X.min(axis=1)
    row_range = row_max - row_min
    row_cv = _safe_div(row_std, row_mean.abs())

    out["eng_row_mean"] = row_mean
    out["eng_row_std"] = row_std
    out["eng_row_max"] = row_max
    out["eng_row_min"] = row_min
    out["eng_row_range"] = row_range
    out["eng_row_cv"] = row_cv.replace([np.inf, -np.inf], np.nan).fillna(0.0)

    # Row entropy over the empirical distribution of the row's values
    # (discretised into 10 quantile bins fitted on train via attrs)
    bins = df.attrs.get("entropy_bins")
    if bins is not None:
        binned = np.clip(np.digitize(X.to_numpy(), bins), 0, len(bins))
        counts = np.stack(
            [(binned == k).sum(axis=1) for k in range(len(bins) + 1)], axis=1
        ).astype(float)
        p = counts / np.maximum(counts.sum(axis=1, keepdims=True), 1)
        out["eng_row_entropy"] = -(p * np.log(p + 1e-12)).sum(axis=1)
    else:
        out["eng_row_entropy"] = 0.0

    # Pairwise products of top-variance columns (fit on train)
    top_cols = df.attrs.get("top_var_cols", numeric_cols[:top_var_k])
    top_cols = [c for c in top_cols if c in df.columns][:top_var_k]
    for i in range(len(top_cols)):
        for j in range(i + 1, len(top_cols)):
            a, b = top_cols[i], top_cols[j]
            out[f"eng_prod_{a}__x__{b}"] = (
                pd.to_numeric(df[a], errors="coerce").fillna(0.0)
                * pd.to_numeric(df[b], errors="coerce").fillna(0.0)
            )

    # Row-wise z-score summaries (top-variance features)
    if top_cols:
        Z = df[top_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
        zstats = df.attrs.get("top_var_zstats")
        if zstats is not None:
            mu = np.array([zstats[c][0] for c in top_cols])
            sd = np.array([zstats[c][1] for c in top_cols])
            Zs = (Z.to_numpy() - mu) / np.where(sd < 1e-9, 1.0, sd)
            out["eng_z_absmean"] = np.abs(Zs).mean(axis=1)
            out["eng_z_absmax"] = np.abs(Zs).max(axis=1)
            out["eng_z_std"] = Zs.std(axis=1)

    return out


def compute_top_variance_columns(
    df_train: pd.DataFrame, numeric_cols: list, k: int = 5
) -> list:
    """Top-k numeric columns by variance, computed on TRAIN only."""
    X = df_train[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    variances = X.var()
    return variances.sort_values(ascending=False).head(k).index.tolist()


def compute_zstats(df_train: pd.DataFrame, cols: list) -> dict:
    """(mean, std) per column on TRAIN only, for row z-scores."""
    X = df_train[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    return {c: (float(X[c].mean()), float(X[c].std() + 1e-9)) for c in cols}


def compute_entropy_bins(df_train: pd.DataFrame, numeric_cols: list, n_bins: int = 10) -> np.ndarray:
    """Quantile bin edges over pooled train values for row-entropy."""
    pooled = df_train[numeric_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy().ravel()
    pooled = pooled[np.isfinite(pooled)]
    if len(pooled) == 0:
        return np.array([])
    return np.quantile(pooled, np.linspace(0, 1, n_bins + 1)[1:-1])
