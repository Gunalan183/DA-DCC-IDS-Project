"""
Open-set feature path (paper §IV-A Layer 3/4):

- Statistical engineered features only; NO device one-hot,
  NO temporal/burst features.
- Down-selected to 52 features by binary-LGBM importance
  (feature_selection.py), fit on train + unknown-tune only.
"""

import pandas as pd

from src.features import statistical_features as sf


def build_open_set_frame(
    df: pd.DataFrame,
    numeric_cols: list,
    categorical_cols: list,
    train_idx: list,
) -> pd.DataFrame:
    """
    Build the open-set feature pool (unscaled). Device identity is NOT
    a feature here — it partitions the Gaussians downstream.
    """
    df = df.copy()
    df.attrs["top_var_cols"] = sf.compute_top_variance_columns(
        df.iloc[train_idx], numeric_cols, k=5
    )
    df.attrs["top_var_zstats"] = sf.compute_zstats(df.iloc[train_idx], df.attrs["top_var_cols"])
    df.attrs["entropy_bins"] = sf.compute_entropy_bins(df.iloc[train_idx], numeric_cols)

    base = df[numeric_cols + categorical_cols].reset_index(drop=True)
    parts = [base]
    parts.append(sf.row_statistical_features(df, numeric_cols).reset_index(drop=True))

    miss_cols = df.attrs.get("miss_cols", [])
    if miss_cols:
        parts.append(df[miss_cols].reset_index(drop=True))

    frame = pd.concat(parts, axis=1)
    return frame.loc[:, ~frame.columns.duplicated()]
