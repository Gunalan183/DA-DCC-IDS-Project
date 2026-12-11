"""
Fit the simplified OOD detector and calibrate its threshold.

Reads  dataset/processed/{train,known_test,unknown_test}.parquet
        backend/models/lgbm_classifier.pkl
Writes backend/models/{ood_params.pkl, ood_reference.npy, ood_config.json}
Writes reports/evaluation/ood_metrics.json + ood_score_distribution.png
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
from sklearn.metrics import average_precision_score, roc_auc_score

from backend.ml.model import LightGBMAttackClassifier
from backend.ml.ood_detector import OODDetector

DATA_DIR = Path("dataset/processed")
MODEL_DIR = Path("backend/models")
REPORT_DIR = Path("reports/evaluation")

TARGET_KNOWN_RATE = 0.95  # accept 95% of known samples as known


def load_split(name: str):
    df = pd.read_parquet(DATA_DIR / name)
    feature_cols = [c for c in df.columns if c != "attack_class"]
    return df[feature_cols], df["attack_class"]


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Phase 5: Simplified OOD Detection (MSP + Mahalanobis + KNN)")
    print("=" * 60)

    # 1. Load data and classifier
    print("\n[1/5] Loading data and classifier...")
    X_train, y_train = load_split("train.parquet")
    X_known, _ = load_split("known_test.parquet")
    X_unknown, y_unknown = load_split("unknown_test.parquet")
    clf = LightGBMAttackClassifier.load(str(MODEL_DIR / "lgbm_classifier.pkl"))
    print(f"  Train: {X_train.shape} | Known test: {X_known.shape} | Unknown test: {X_unknown.shape}")

    # 2. Fit OOD detector on known training data
    print("\n[2/5] Fitting OOD detector...")
    detector = OODDetector(k=5, reference_size=15000)
    detector.fit(X_train, y_train, classifier=clf)

    # 3. Score test sets
    print("\n[3/5] Scoring test sets...")
    s_known, c_known = detector.score(X_known, classifier=clf, return_components=True)
    s_unknown, c_unknown = detector.score(X_unknown, classifier=clf, return_components=True)
    print(f"  Known score:   mean={s_known.mean():.3f}  p5={np.percentile(s_known,5):.3f}")
    print(f"  Unknown score: mean={s_unknown.mean():.3f}  p95={np.percentile(s_unknown,95):.3f}")

    # 4. Calibrate threshold + evaluate
    print("\n[4/5] Calibrating threshold and evaluating...")
    detector.calibrate_threshold(X_known, classifier=clf, target_known_rate=TARGET_KNOWN_RATE)
    thr = detector.threshold

    known_accepted = detector.is_known(s_known).mean()
    unknown_rejected = (~detector.is_known(s_unknown)).mean()

    # Use a subsample of known for AUROC if needed (full is fine: 34k+41k)
    y_true = np.concatenate([np.ones(len(s_known)), np.zeros(len(s_unknown))])
    y_score = np.concatenate([s_known, s_unknown])
    auroc = roc_auc_score(y_true, y_score)
    auprc = average_precision_score(y_true, y_score)

    # Per-unknown-class rejection rates
    unknown_names = {7: "xss", 8: "scanning", 9: "mitm"}
    per_class = {}
    unk_mask_known = detector.is_known(s_unknown)
    for cls_id, name in unknown_names.items():
        mask = (y_unknown == cls_id).to_numpy()
        if mask.sum() > 0:
            per_class[name] = {
                "n": int(mask.sum()),
                "rejection_rate": float((~unk_mask_known[mask]).mean()),
                "mean_score": float(s_unknown[mask].mean()),
            }

    print(f"  Threshold:              {thr:.4f}")
    print(f"  Known acceptance rate:  {known_accepted:.2%} (target {TARGET_KNOWN_RATE:.0%})")
    print(f"  Unknown rejection rate: {unknown_rejected:.2%}")
    print(f"  AUROC:  {auroc:.4f}")
    print(f"  AUPRC:  {auprc:.4f}")
    for name, d in per_class.items():
        print(f"  {name:<10} n={d['n']:>6}  reject={d['rejection_rate']:.2%}  mean_score={d['mean_score']:.3f}")

    # Score distribution plot
    plt.figure(figsize=(10, 5))
    plt.hist(s_known, bins=60, alpha=0.6, label=f"Known (n={len(s_known):,})", color="steelblue")
    plt.hist(s_unknown, bins=60, alpha=0.6, label=f"Unknown (n={len(s_unknown):,})", color="tomato")
    plt.axvline(thr, color="black", linestyle="--", label=f"Threshold={thr:.3f}")
    plt.title("OOD Score Distribution (higher = more known)", fontsize=14, fontweight="bold")
    plt.xlabel("OOD Score", fontsize=12)
    plt.ylabel("Count", fontsize=12)
    plt.legend()
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "ood_score_distribution.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"  Saved: {REPORT_DIR}/ood_score_distribution.png")

    metrics = {
        "signals": ["msp", "mahalanobis", "knn"],
        "threshold": float(thr),
        "target_known_rate": TARGET_KNOWN_RATE,
        "known_acceptance_rate": float(known_accepted),
        "unknown_rejection_rate": float(unknown_rejected),
        "auroc": float(auroc),
        "auprc": float(auprc),
        "per_unknown_class": per_class,
        "known_score_mean": float(s_known.mean()),
        "unknown_score_mean": float(s_unknown.mean()),
    }
    with open(REPORT_DIR / "ood_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"  Saved: {REPORT_DIR}/ood_metrics.json")

    # 5. Save detector artifacts
    print("\n[5/5] Saving OOD detector artifacts...")
    detector.save(str(MODEL_DIR))

    print("\n" + "=" * 60)
    print("OOD Detection Complete")
    print("=" * 60)
    print(f"Threshold: {thr:.4f} | AUROC: {auroc:.4f} | Unknown rejection: {unknown_rejected:.2%}")


if __name__ == "__main__":
    main()
