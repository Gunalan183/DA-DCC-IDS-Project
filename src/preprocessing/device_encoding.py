"""
Device encoding (P6): one-hot encode the device column for the
closed-set feature path. The open-set path keeps device OUT of the
feature vector — device identity is used only for the Gaussian
partitioning in the OOD stage.
"""

import pandas as pd


def device_one_hot(df: pd.DataFrame, devices: list, col: str = "device") -> pd.DataFrame:
    out = df.copy()
    for d in devices:
        out[f"dev_{d}"] = (out[col] == d).astype(int)
    return out
