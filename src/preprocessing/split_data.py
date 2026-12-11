"""
Burst-grouped splitting (P8).

The paper's closed-set split keeps each device burst inside one
partition. Burst counters reset every 50 rows (seq_*_change10),
so we adopt a 50-row burst group: consecutive chunks of BURST_SIZE
rows within each (device, type) block form one group. Stratified
group assignment keeps class proportions while guaranteeing no
burst leaks across train/val/test.

Open-set backbone uses a plain stratified 70/15/15 split over the
six/seven known classes, then is re-aligned to the closed-set
partition sizes (paper §III-C1).
"""

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedShuffleSplit, train_test_split

BURST_SIZE = 50
RANDOM_STATE = 42


def assign_burst_groups(df: pd.DataFrame, burst_size: int = BURST_SIZE) -> np.ndarray:
    """
    Assign a burst-group id per row.

    Rows are grouped in file order; every `burst_size` consecutive rows
    inside the same (device, attack_class) block share a group id.
    A new group starts whenever device or class changes OR every
    burst_size rows.
    """
    groups = np.empty(len(df), dtype=np.int64)
    gid = 0
    prev_key = None
    count_in_burst = 0

    # Iterate over blocks to keep it fast
    keys = list(zip(df["device"].astype(str), df["attack_class"]))
    for i, key in enumerate(keys):
        if key != prev_key or count_in_burst >= burst_size:
            gid += 1
            prev_key = key
            count_in_burst = 0
        groups[i] = gid
        count_in_burst += 1
    return groups


def burst_grouped_split(
    df: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
    seed: int = RANDOM_STATE,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Split indices into train/val/test keeping burst groups intact.

    Strategy: assign each burst group the majority class of its rows,
    then stratified-split the GROUPS (not rows) by class.
    """
    groups = assign_burst_groups(df)
    df_g = pd.DataFrame({"group": groups, "attack_class": df["attack_class"].to_numpy()})

    # Majority class per group
    grp_class = df_g.groupby("group")["attack_class"].agg(lambda s: s.mode().iat[0])
    grp_keys = grp_class.index.to_numpy()

    # Stratified split on groups
    tr_g, tmp_g = train_test_split(
        grp_keys, test_size=1 - train_frac, random_state=seed,
        stratify=grp_class.loc[grp_keys].to_numpy(),
    )
    va_g, te_g = train_test_split(
        tmp_g, test_size=val_frac / (1 - train_frac), random_state=seed,
        stratify=grp_class.loc[tmp_g].to_numpy(),
    )

    tr_mask = np.isin(groups, tr_g)
    va_mask = np.isin(groups, va_g)
    te_mask = np.isin(groups, te_g)
    return np.where(tr_mask)[0], np.where(va_mask)[0], np.where(te_mask)[0]


def stratified_split(
    df: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
    seed: int = RANDOM_STATE,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Plain stratified row-level split (open-set backbone)."""
    tr_idx, tmp_idx = next(
        StratifiedShuffleSplit(
            n_splits=1, test_size=1 - train_frac, random_state=seed
        ).split(df, df["attack_class"])
    )
    va_idx, te_idx = next(
        StratifiedShuffleSplit(
            n_splits=1,
            test_size=val_frac / (1 - train_frac),
            random_state=seed,
        ).split(df.iloc[tmp_idx], df.iloc[tmp_idx]["attack_class"])
    )
    return tr_idx, tmp_idx[va_idx], tmp_idx[te_idx]


def split_unknown(df_unknown: pd.DataFrame, seed: int = RANDOM_STATE) -> tuple[np.ndarray, np.ndarray]:
    """One-time 50/50 tune/eval partition of the unknown set."""
    tune_idx, eval_idx = train_test_split(
        np.arange(len(df_unknown)), test_size=0.5, random_state=seed
    )
    return tune_idx, eval_idx
