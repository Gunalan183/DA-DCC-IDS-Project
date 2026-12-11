"""
Open-set feature selection (paper §III-C3 / §IV-A):

"a binary LightGBM importance filter trims the 166-feature open-set
pool to 52 features after burst-aware realignment."

We train a binary LightGBM (known vs unknown) on the engineered
open-set pool using train + unknown-tune rows, rank features by
gain importance, and keep the top-52. Fitting uses ONLY permitted
partitions (train known + unknown tuning rows — never eval).
"""

import json
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

N_SELECTED = 52


def select_open_set_features(
    X_known_train: pd.DataFrame,
    X_unknown_tune: pd.DataFrame,
    n_select: int = N_SELECTED,
    seed: int = 42,
) -> list:
    """
    Binary known-vs-unknown LightGBM importance ranking.
    Returns the top-n_select feature names.
    """
    X = pd.concat([X_known_train, X_unknown_tune], ignore_index=True)
    y = np.concatenate(
        [np.zeros(len(X_known_train)), np.ones(len(X_unknown_tune))]
    )

    # Importance ranking needs numeric input: ordinal-encode object cols
    from sklearn.preprocessing import OrdinalEncoder

    obj_cols = X.select_dtypes(include=["object", "string"]).columns.tolist()
    if obj_cols:
        # ArrowDtype 'str' columns reject numeric assignment -> cast to object first
        X = X.astype({c: "object" for c in obj_cols})
        enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        encoded = enc.fit_transform(X[obj_cols].astype(str))
        for j, c in enumerate(obj_cols):
            X[c] = encoded[:, j].astype(float)
    X = X.infer_objects(copy=False).astype("float64")

    clf = lgb.LGBMClassifier(
        n_estimators=200,
        learning_rate=0.05,
        num_leaves=31,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=seed,
        n_jobs=-1,
        verbose=-1,
    )
    clf.fit(X, y)
    booster = clf.booster_
    names = booster.feature_name()
    imp = booster.feature_importance(importance_type="gain")
    ranked = [n for _, n in sorted(zip(imp, names), reverse=True)]
    selected = ranked[:n_select]

    # Persist ranking for auditability
    Path("models/research").mkdir(parents=True, exist_ok=True)
    with open("models/research/open_set_feature_ranking.json", "w") as f:
        json.dump({"selected": selected, "ranking": ranked}, f, indent=2)

    return selected
