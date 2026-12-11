"""
Run the data preprocessing pipeline.

Produces:
  dataset/processed/train.parquet         - known-class training split
  dataset/processed/known_test.parquet    - known-class held-out test split
  dataset/processed/unknown_test.parquet  - unknown-class samples (open-set eval)
  dataset/processed/test.parquet          - combined known_test + unknown_test
  backend/models/preprocessor.pkl         - fitted preprocessor
  backend/models/feature_names.json       - feature metadata
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import pandas as pd
from sklearn.model_selection import train_test_split

from backend.ml.dataset_loader import TONIoTDatasetLoader
from backend.ml.preprocessor import TrafficPreprocessor

CSV_PATH = "train_test_network.csv"
OUTPUT_DIR = Path("dataset/processed")
MODEL_DIR = Path("backend/models")
RANDOM_STATE = 42
TEST_SIZE = 0.2


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Phase 3: Data Preprocessing")
    print("=" * 60)

    # 1. Load and map classes
    print("\n[1/5] Loading dataset...")
    loader = TONIoTDatasetLoader(CSV_PATH)
    df = loader.load_data()
    df = loader.map_classes()
    known_df, unknown_df = loader.split_known_unknown()
    print(f"  Total rows:      {len(df):,}")
    print(f"  Known rows:      {len(known_df):,}")
    print(f"  Unknown rows:    {len(unknown_df):,}")

    # 2. Train/test split on known classes (stratified)
    print("\n[2/5] Splitting known classes (train/test)...")
    train_raw, known_test_raw = train_test_split(
        known_df,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=known_df["attack_class"],
    )
    print(f"  Train:       {len(train_raw):,}")
    print(f"  Known test:  {len(known_test_raw):,}")

    # 3. Fit preprocessor on train only (no leakage)
    print("\n[3/5] Fitting preprocessor on training data...")
    preprocessor = TrafficPreprocessor()
    X_train = preprocessor.fit_transform(train_raw)
    y_train = train_raw["attack_class"]

    X_known_test = preprocessor.transform(known_test_raw)
    X_unknown_test = preprocessor.transform(unknown_df)

    # 4. Assemble output DataFrames
    print("\n[4/5] Saving processed splits...")

    train_out = X_train.copy()
    train_out["attack_class"] = y_train.to_numpy()
    train_out.to_parquet(OUTPUT_DIR / "train.parquet", index=False)

    known_test_out = X_known_test.copy()
    known_test_out["attack_class"] = known_test_raw["attack_class"].to_numpy()
    known_test_out.to_parquet(OUTPUT_DIR / "known_test.parquet", index=False)

    unknown_test_out = X_unknown_test.copy()
    unknown_test_out["attack_class"] = unknown_df["attack_class"].to_numpy()
    unknown_test_out.to_parquet(OUTPUT_DIR / "unknown_test.parquet", index=False)

    test_out = pd.concat([known_test_out, unknown_test_out], ignore_index=True)
    test_out.to_parquet(OUTPUT_DIR / "test.parquet", index=False)

    print(f"  train.parquet          {train_out.shape}")
    print(f"  known_test.parquet     {known_test_out.shape}")
    print(f"  unknown_test.parquet   {unknown_test_out.shape}")
    print(f"  test.parquet           {test_out.shape}")

    # 5. Save fitted artifacts
    print("\n[5/5] Saving preprocessor artifacts...")
    preprocessor.save(str(MODEL_DIR))

    # Summary
    print("\n" + "=" * 60)
    print("Preprocessing Summary")
    print("=" * 60)
    print(f"Numeric features:      {len(preprocessor.numeric_features)}")
    print(f"Categorical features:  {len(preprocessor.categorical_features)}")
    print(f"Total features:        {len(preprocessor.feature_names)}")
    print("\nTrain class distribution:")
    print(y_train.value_counts().sort_index().to_string())
    print("\nDone. Outputs in dataset/processed/ and backend/models/")


if __name__ == "__main__":
    main()
