"""
Closed-set feature path (paper §III-C3, §IV-A):

- All engineered features retained (target ~177).
- Includes device one-hot encoding.
- Includes temporal/burst features (win5_*, win20_*, seq_*, tf_*).
- Includes miss_* missingness indicators (computed pre-imputation and
  carried on df.attrs["miss_cols"]).
"""

import pandas as pd

from src.features import statistical_features as sf
from src.features import temporal_features as tf
from src.preprocessing import device_encoding as de


def build_closed_set_frame(
    df: pd.DataFrame,
    numeric_cols: list,
    categorical_cols: list,
    devices: list,
    train_idx: list,
    burst_size: int = 50,
) -> pd.DataFrame:
    """
    Build the full closed-set feature matrix (unscaled; scaling is a
    separate fitted step). `train_idx` is used ONLY to fit the
    train-derived statistics (top-variance cols, zstats, entropy bins).
    """
    df = df.copy()
    df.attrs["top_var_cols"] = sf.compute_top_variance_columns(
        df.iloc[train_idx], numeric_cols, k=5
    )
    df.attrs["top_var_zstats"] = sf.compute_zstats(df.iloc[train_idx], df.attrs["top_var_cols"])
    df.attrs["entropy_bins"] = sf.compute_entropy_bins(df.iloc[train_idx], numeric_cols)

    base = df[numeric_cols + categorical_cols].reset_index(drop=True)
    parts = [base]

    # Device one-hot (closed-set path only)
    dev_oh = de.device_one_hot(df, devices)
    dev_cols = [c for c in dev_oh.columns if c.startswith("dev_")]
    parts.append(dev_oh[dev_cols].reset_index(drop=True))

    # Statistical engineered features
    parts.append(sf.row_statistical_features(df, numeric_cols).reset_index(drop=True))

    # Temporal/burst engineered features
    parts.append(tf.temporal_features(df, burst_size=burst_size).reset_index(drop=True))

    # Missingness indicators (precomputed on raw df in prepare())
    miss_cols = df.attrs.get("miss_cols", [])
    if miss_cols:
        parts.append(df[miss_cols].reset_index(drop=True))

    frame = pd.concat(parts, axis=1)
    return frame.loc[:, ~frame.columns.duplicated()]
