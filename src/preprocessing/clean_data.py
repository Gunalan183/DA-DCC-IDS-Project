"""
Cleaning steps: constant-column removal and basic hygiene (P2/P3 area).
"""

import pandas as pd


def drop_constant_columns(df: pd.DataFrame, exclude: set) -> tuple[pd.DataFrame, list]:
    """Drop columns with a single unique value. Returns (df, dropped)."""
    candidates = [c for c in df.columns if c not in exclude]
    constant = [
        c for c in candidates
        if df[c].nunique(dropna=False) <= 1
    ]
    return df.drop(columns=constant), constant


def add_missingness_indicators(df: pd.DataFrame, feature_cols: list, prefix: str = "miss_") -> pd.DataFrame:
    """
    P3: binary missingness indicators. Missingness in TON_IoT is structural
    (each device lacks sensors its hardware doesn't have), so indicators
    preserve device-of-origin signal that imputation would erase.

    MUST be called on the RAW (pre-imputation) frame. Returns a frame
    containing ONLY the indicator columns.
    """
    out = pd.DataFrame(index=df.index)
    for c in feature_cols:
        if c in df.columns and df[c].isnull().any():
            out[f"{prefix}{c}"] = df[c].isnull().astype(int)
    return out
