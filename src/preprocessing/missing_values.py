"""
Missing-value treatment (P4): zero imputation for numeric features,
"missing" constant for categoricals — matching the paper's choice of
zero-fill plus binary indicators rather than median imputation.
"""

import numpy as np
import pandas as pd


def zero_impute_numeric(df: pd.DataFrame, numeric_cols: list) -> pd.DataFrame:
    out = df.copy()
    for c in numeric_cols:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce").fillna(0.0)
    return out


def fill_categoricals(df: pd.DataFrame, cat_cols: list, fill: str = "missing") -> pd.DataFrame:
    out = df.copy()
    for c in cat_cols:
        if c in out.columns:
            out[c] = out[c].astype("object").where(out[c].notna(), fill)
            out[c] = out[c].astype(str).replace({"nan": fill, "None": fill})
    return out
