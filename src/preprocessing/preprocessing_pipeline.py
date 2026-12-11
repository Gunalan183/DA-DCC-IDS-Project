"""
End-to-end preprocessing orchestrator (paper §III-C, Table 4 P1–P11).

Produces, under data/processed/research/:
  closed_set/{train,validation,test}.parquet   (engineered feature frame, scaled)
  open_set/{train,validation,test}.parquet     (52 selected features, scaled)
  open_set/{unknown_tune,unknown_eval}.parquet
  artifacts: feature scaler, schemas, split manifest

Index convention: all split indices are POSITIONS into the full
merged frame `df` (row order preserved end-to-end). Feature frames
are built once on `df`; partitions are views via iloc.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.features.closed_set_features import build_closed_set_frame
from src.features.feature_schema import FeatureSchema
from src.features.feature_selection import select_open_set_features
from src.features.open_set_features import build_open_set_frame
from src.preprocessing.clean_data import drop_constant_columns
from src.preprocessing.labels import KNOWN_CLASSES, UNKNOWN_CLASSES, NON_FEATURE_COLUMNS
from src.preprocessing.missing_values import fill_categoricals, zero_impute_numeric
from src.preprocessing.scaling import FeatureScaler
from src.preprocessing.split_data import (
    burst_grouped_split,
    split_unknown,
)

RANDOM_STATE = 42
OUTPUT_DIR = Path("data/processed/research")
MODELS_DIR = Path("models/research")

TARGET_CLASSES = {**KNOWN_CLASSES, **UNKNOWN_CLASSES}
KNOWN_VALUES = set(KNOWN_CLASSES.values())


def load_merged(path: str = "data/interim/merged/ton_iot_merged.parquet") -> pd.DataFrame:
    df = pd.read_parquet(path)
    df["attack_class"] = df["type"].str.lower().map(TARGET_CLASSES)
    unmapped = df[df["attack_class"].isna()]["type"].unique()
    if len(unmapped):
        print(f"WARNING unmapped types dropped: {unmapped}")
        df = df[df["attack_class"].notna()].copy()
    df["attack_class"] = df["attack_class"].astype(int)
    return df.reset_index(drop=True)


def identify_columns(df: pd.DataFrame):
    feature_cols = [c for c in df.columns if c not in NON_FEATURE_COLUMNS]
    numeric = df[feature_cols].select_dtypes(include=[np.number]).columns.tolist()
    categorical = [c for c in feature_cols if c not in numeric]
    return feature_cols, numeric, categorical


def prepare(df: pd.DataFrame):
    """P2–P7: drop constants, missingness indicators (pre-imputation),
    zero-impute numeric, fill categoricals."""
    from src.preprocessing.clean_data import add_missingness_indicators

    feature_cols, numeric, categorical = identify_columns(df)
    df, dropped = drop_constant_columns(df, NON_FEATURE_COLUMNS)
    if dropped:
        print(f"  dropped constant columns: {dropped}")
        feature_cols = [c for c in feature_cols if c not in dropped]
        numeric = [c for c in numeric if c not in dropped]
        categorical = [c for c in categorical if c not in dropped]

    # Indicators MUST be computed while NaNs still exist
    miss_frame = add_missingness_indicators(df, numeric + categorical)
    miss_cols = miss_frame.columns.tolist()
    for c in miss_cols:
        df[c] = miss_frame[c].to_numpy()
    df.attrs["miss_cols"] = miss_cols
    if miss_cols:
        print(f"  missingness indicators: {len(miss_cols)}")

    df = zero_impute_numeric(df, numeric)
    df = fill_categoricals(df, categorical)
    return df, feature_cols, numeric, categorical


def _save_partition(frame: pd.DataFrame, meta: pd.DataFrame, idx: np.ndarray,
                    out_dir: Path, name: str):
    part = frame.iloc[idx].reset_index(drop=True)
    m = meta.iloc[idx].reset_index(drop=True)
    part.to_parquet(out_dir / f"{name}.parquet", index=False)
    m.to_parquet(out_dir / f"{name}_meta.parquet", index=False)
    return part.shape


def run_pipeline(merged_path: str = "data/interim/merged/ton_iot_merged.parquet"):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Research preprocessing pipeline (paper Table 4)")
    print("=" * 60)

    # ---- Load + label ----
    print("\n[1/8] Loading merged data...")
    df = load_merged(merged_path)
    is_known = df["attack_class"].isin(KNOWN_VALUES).to_numpy()
    known_pos = np.where(is_known)[0]
    unknown_pos = np.where(~is_known)[0]
    print(f"  known={len(known_pos):,}  unknown={len(unknown_pos):,}  total={len(df):,}")

    # ---- Prepare (P2–P7) ----
    print("\n[2/8] Cleaning + imputation...")
    df, feature_cols, numeric, categorical = prepare(df)
    print(f"  features={len(feature_cols)} (numeric={len(numeric)}, cat={len(categorical)})")

    # ---- Splits (P8): positions into df ----
    print("\n[3/8] Splitting (burst-grouped 70/15/15 + unknown tune/eval)...")
    known_df = df.iloc[known_pos]
    unknown_df = df.iloc[unknown_pos]

    tr_k, va_k, te_k = burst_grouped_split(known_df)
    tr_idx = known_pos[tr_k]
    va_idx = known_pos[va_k]
    te_idx = known_pos[te_k]

    ut_k, ue_k = split_unknown(unknown_df)
    ut_idx = unknown_pos[ut_k]
    ue_idx = unknown_pos[ue_k]

    sizes = {"train": int(len(tr_idx)), "val": int(len(va_idx)), "test": int(len(te_idx))}
    print(f"  known split: {sizes}")
    print(f"  unknown tune={len(ut_idx):,} eval={len(ue_idx):,}")

    manifest = {
        "seed": RANDOM_STATE,
        "burst_size": 50,
        "closed_set_split": sizes,
        "unknown_tune": int(len(ut_idx)),
        "unknown_eval": int(len(ue_idx)),
        "train_indices": tr_idx.tolist(),
        "val_indices": va_idx.tolist(),
        "test_indices": te_idx.tolist(),
        "unknown_tune_indices": ut_idx.tolist(),
        "unknown_eval_indices": ue_idx.tolist(),
    }
    with open(OUTPUT_DIR / "split_manifest.json", "w") as f:
        json.dump(manifest, f)

    # ---- Feature frames (fit stats on train only) ----
    print("\n[4/8] Building closed-set feature frame...")
    devices = sorted(df["device"].astype(str).unique().tolist())
    print(f"  devices found: {devices}")
    cs_frame = build_closed_set_frame(df, numeric, categorical, devices, tr_idx.tolist())
    print(f"  closed-set features: {cs_frame.shape[1]}")

    print("\n[5/8] Building open-set feature pool...")
    os_pool = build_open_set_frame(df, numeric, categorical, tr_idx.tolist())
    print(f"  open-set pool: {os_pool.shape[1]}")

    meta = df[["attack_class", "device", "type"]].copy()

    # ---- Scale (fit on train only) ----
    print("\n[6/8] Fitting scaler on train partition...")
    cs_scaler = FeatureScaler()
    cs_scaler.fit(cs_frame.iloc[tr_idx], cs_frame.columns.tolist())
    cs_scaler.save(str(MODELS_DIR / "closed_set_scaler.pkl"))

    # ---- Open-set 52-feature selection (train + unknown-tune only) ----
    print("\n[7/8] Selecting 52 open-set features (binary LGBM importance)...")
    selected = select_open_set_features(
        os_pool.iloc[tr_idx], os_pool.iloc[ut_idx]
    )
    print(f"  selected {len(selected)} features")

    os_frame = os_pool[selected]
    os_scaler = FeatureScaler()
    os_scaler.fit(os_frame.iloc[tr_idx], selected)
    os_scaler.save(str(MODELS_DIR / "open_set_scaler.pkl"))

    # ---- Write partitions ----
    print("\n[8/8] Writing partitions...")
    cs_dir = OUTPUT_DIR / "closed_set"
    os_dir = OUTPUT_DIR / "open_set"
    cs_dir.mkdir(exist_ok=True)
    os_dir.mkdir(exist_ok=True)

    # Transform once on full frames, then slice — cheaper than per-partition
    cs_scaled = cs_scaler.transform(cs_frame, cs_frame.columns.tolist())
    os_scaled = os_scaler.transform(os_frame, selected)

    for name, idx in [("train", tr_idx), ("validation", va_idx), ("test", te_idx)]:
        _save_partition(cs_scaled, meta, idx, cs_dir, name)
        _save_partition(os_scaled, meta, idx, os_dir, name)

    _save_partition(os_scaled, meta, ut_idx, os_dir, "unknown_tune")
    _save_partition(os_scaled, meta, ue_idx, os_dir, "unknown_eval")

    # Schemas
    FeatureSchema("closed_set").set_features(cs_frame.columns.tolist()).save()
    FeatureSchema("open_set").set_features(selected).save()

    print("\nDone. Outputs:")
    for p in sorted(OUTPUT_DIR.rglob("*.parquet")):
        print(f"  {p} ({p.stat().st_size/1e6:.1f} MB)")


if __name__ == "__main__":
    run_pipeline()
