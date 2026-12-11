"""
Train the LightGBM classifier on processed data and evaluate it.

Reads  dataset/processed/train.parquet
Writes backend/models/lgbm_classifier.pkl (+ class_names.json, feature_importances.csv)
Writes reports/evaluation/metrics.json + confusion_matrix.png
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from backend.ml.model import CLASS_NAMES, LightGBMAttackClassifier

DATA_DIR = Path("dataset/processed")
MODEL_DIR = Path("backend/models")
REPORT_DIR = Path("reports/evaluation")


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Phase 4: ML Model Training (LightGBM)")
    print("=" * 60)

    # 1. Load data
    print("\n[1/4] Loading processed data...")
    train_df = pd.read_parquet(DATA_DIR / "train.parquet")
    test_df = pd.read_parquet(DATA_DIR / "known_test.parquet")

    feature_cols = [c for c in train_df.columns if c != "attack_class"]
    X_train, y_train = train_df[feature_cols], train_df["attack_class"]
    X_test, y_test = test_df[feature_cols], test_df["attack_class"]
    print(f"  Train: {X_train.shape},  Test: {X_test.shape}")
    print(f"  Features: {len(feature_cols)}")

    # 2. Train
    print("\n[2/4] Training LightGBM classifier...")
    clf = LightGBMAttackClassifier()
    clf.fit(X_train, y_train)

    # 3. Evaluate
    print("\n[3/4] Evaluating on known-class test set...")
    y_pred = clf.predict(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, average="weighted")
    recall = recall_score(y_test, y_pred, average="weighted")
    f1 = f1_score(y_test, y_pred, average="weighted")
    report = classification_report(
        y_test,
        y_pred,
        target_names=[CLASS_NAMES.get(int(c), str(c)) for c in sorted(y_test.unique())],
        output_dict=True,
        zero_division=0,
    )

    print(f"  Accuracy:  {accuracy:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  F1 (w):    {f1:.4f}")
    print("\n  Per-class report:")
    print(classification_report(
        y_test, y_pred,
        target_names=[CLASS_NAMES.get(int(c), str(c)) for c in sorted(y_test.unique())],
        zero_division=0,
    ))

    # Confusion matrix
    labels = sorted(y_test.unique())
    names = [CLASS_NAMES.get(int(c), str(c)) for c in labels]
    cm = confusion_matrix(y_test, y_pred, labels=labels)

    plt.figure(figsize=(10, 8))
    sns.heatmap(
        cm, annot=True, fmt="d", cmap="Blues",
        xticklabels=names, yticklabels=names,
    )
    plt.title("Confusion Matrix - Known Classes", fontsize=14, fontweight="bold")
    plt.xlabel("Predicted", fontsize=12)
    plt.ylabel("Actual", fontsize=12)
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "confusion_matrix.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"  Saved: {REPORT_DIR}/confusion_matrix.png")

    # Save metrics
    metrics = {
        "model": "LightGBM",
        "accuracy": float(accuracy),
        "precision_weighted": float(precision),
        "recall_weighted": float(recall),
        "f1_weighted": float(f1),
        "per_class": report,
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "n_features": int(len(feature_cols)),
    }
    with open(REPORT_DIR / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"  Saved: {REPORT_DIR}/metrics.json")

    # 4. Save model
    print("\n[4/4] Saving model artifacts...")
    clf.save(str(MODEL_DIR))

    print("\n" + "=" * 60)
    print("Training Complete")
    print("=" * 60)
    print(f"Model:      backend/models/lgbm_classifier.pkl")
    print(f"Accuracy:   {accuracy:.2%} (target: >85%)")
    print(f"Top features:")
    imp = pd.read_csv(MODEL_DIR / "feature_importances.csv").head(10)
    for _, row in imp.iterrows():
        print(f"  {row['feature']:<30} {row['importance']:.1f}")


if __name__ == "__main__":
    main()
