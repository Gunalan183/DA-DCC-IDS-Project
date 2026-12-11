"""
Class balancing (P11): inverse-frequency weights with a 3x boost on
attack classes, applied ONLY to the training partition (paper §V-A).

w_c ∝ 1/f_c, and attack classes (non-normal) get an additional 3x.
"""

import numpy as np
import pandas as pd

ATTACK_BOOST = 3.0
NORMAL_CLASS = 0


def compute_sample_weights(y_train: pd.Series) -> np.ndarray:
    """
    Per-sample weights for the training partition only.

    Returns float32 array aligned with y_train order.
    """
    counts = y_train.value_counts()
    inv_freq = {cls: 1.0 / counts[cls] for cls in counts.index}

    weights = []
    for cls in y_train.to_numpy():
        w = inv_freq[cls]
        if cls != NORMAL_CLASS:
            w *= ATTACK_BOOST
        weights.append(w)
    return np.asarray(weights, dtype=np.float32)
