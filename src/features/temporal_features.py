"""
Temporal/burst engineered features (paper §III-C3 closed-set path).

Paper describes:
  - burst-local rolling-window features win5_* and win20_*
  - burst-local sequence counters seq_*_change10
  - rolling resets at every 50-row burst boundary
  - tf_dt_rmean10 / tf_dt_rstd10 / tf_delta_t family (rolling stats of
    inter-record deltas — our CSV has no timestamps, so we use the
    'duration' column and row-index deltas as the documented proxy)

Rolling stats are computed within each (device, attack_class, burst)
block so no statistics cross a burst boundary.
"""

import numpy as np
import pandas as pd

# Features that get rolling statistics (kept small for tractability)
DEFAULT_ROLL_FEATURES = [
    "duration", "src_bytes", "dst_bytes", "src_pkts", "dst_pkts",
    "src_ip_bytes", "dst_ip_bytes", "missed_bytes",
]

WINDOWS = {"win5": 5, "win20": 20}
CHANGE_WINDOW = 10


def _burst_block_ids(df: pd.DataFrame, burst_size: int = 50) -> np.ndarray:
    """Block id per row: increments on device/class change or every burst_size rows."""
    keys = list(zip(df["device"].astype(str), df["attack_class"]))
    ids = np.empty(len(df), dtype=np.int64)
    gid, prev, cnt = 0, None, 0
    for i, k in enumerate(keys):
        if k != prev or cnt >= burst_size:
            gid += 1
            prev, cnt = k, 0
        ids[i] = gid
        cnt += 1
    return ids


def temporal_features(
    df: pd.DataFrame,
    roll_features: list = None,
    burst_size: int = 50,
) -> pd.DataFrame:
    """
    Compute win5/win20 rolling mean+std and seq change counters within
    burst blocks. Returns a DataFrame aligned to df.index.
    """
    if roll_features is None:
        roll_features = [c for c in DEFAULT_ROLL_FEATURES if c in df.columns]

    blocks = _burst_block_ids(df, burst_size)
    work = df.copy()
    work["_block"] = blocks

    pieces = []
    for block_id, blk in work.groupby("_block", sort=False):
        sub = blk[roll_features].apply(pd.to_numeric, errors="coerce")
        feat = pd.DataFrame(index=blk.index)

        for wname, w in WINDOWS.items():
            roll_mean = sub.rolling(w, min_periods=1).mean()
            roll_std = sub.rolling(w, min_periods=1).std().fillna(0.0)
            for c in roll_features:
                feat[f"{wname}_mean_{c}"] = roll_mean[c].to_numpy()
                feat[f"{wname}_std_{c}"] = roll_std[c].to_numpy()

        # seq change counters: number of sign/direction changes in last 10 rows
        for c in roll_features[:4]:  # cap to keep dimensionality sane
            s = sub[c]
            diff = s.diff()
            direction = np.sign(diff).fillna(0)
            changes = (direction != direction.shift(1)).astype(int)
            feat[f"seq_{c}_change{CHANGE_WINDOW}"] = (
                changes.rolling(CHANGE_WINDOW, min_periods=1).sum().to_numpy()
            )

        # tf_dt proxies: rolling mean/std of row-to-row deltas (duration & bytes)
        for c in ["duration", "src_bytes"]:
            if c in sub.columns:
                d = sub[c].diff().abs()
                feat[f"tf_dt_rmean10_{c}"] = (
                    d.rolling(10, min_periods=1).mean().to_numpy()
                )
                feat[f"tf_dt_rstd10_{c}"] = (
                    d.rolling(10, min_periods=1).std().fillna(0.0).to_numpy()
                )
        feat["tf_delta_t"] = np.arange(len(blk)) % burst_size  # position-in-burst proxy

        pieces.append(feat)

    return pd.concat(pieces).sort_index()
