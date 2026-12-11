"""Unit tests for TrafficPreprocessor."""

import numpy as np
import pandas as pd
import pytest

from backend.ml.preprocessor import TrafficPreprocessor


def make_df(n=100, seed=0):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(
        {
            "num_a": rng.normal(size=n),
            "num_b": rng.integers(0, 100, size=n).astype(float),
            "cat_a": rng.choice(["tcp", "udp", "icmp"], size=n),
            "cat_b": rng.choice(["http", "dns", "ssl"], size=n),
            "src_ip": [f"10.0.0.{i}" for i in range(n)],
            "attack_class": rng.integers(0, 3, size=n),
        }
    )


def test_fit_transform_shape_and_no_nan():
    df = make_df()
    pp = TrafficPreprocessor().fit(df)
    X = pp.transform(df)

    # 2 numeric + 2 categorical features; ip/target excluded
    assert X.shape == (100, 4)
    assert list(X.columns) == pp.feature_names
    assert not X.isnull().any().any()


def test_excludes_identifier_and_target_columns():
    pp = TrafficPreprocessor().fit(make_df())
    assert "src_ip" not in pp.feature_names
    assert "attack_class" not in pp.feature_names


def test_unseen_category_and_missing_values():
    df = make_df(50)
    pp = TrafficPreprocessor().fit(df)

    new_row = pd.DataFrame(
        [
            {
                "num_a": 1.5,
                "num_b": np.nan,  # missing numeric -> median imputed
                "cat_a": "sctp",  # unseen category -> encoded as unknown
                "cat_b": None,  # missing categorical -> 'missing'
            }
        ]
    )
    X = pp.transform(new_row)
    assert X.shape == (1, 4)
    assert not X.isnull().any().any()
    # unseen category should encode to -1 (unknown_value)
    cat_a_idx = pp.feature_names.index("cat_a")
    assert X.iloc[0, cat_a_idx] == -1


def test_save_load_roundtrip(tmp_path):
    df = make_df(50)
    pp = TrafficPreprocessor().fit(df)
    pp.save(str(tmp_path))

    loaded = TrafficPreprocessor.load(str(tmp_path / "preprocessor.pkl"))
    X1 = pp.transform(df.head(5))
    X2 = loaded.transform(df.head(5))
    pd.testing.assert_frame_equal(X1, X2)


def test_transform_requires_fit():
    pp = TrafficPreprocessor()
    with pytest.raises(RuntimeError, match="not fitted"):
        pp.transform(make_df(5))
