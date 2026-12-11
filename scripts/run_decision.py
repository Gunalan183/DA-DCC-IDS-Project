"""
Evaluate and calibrate the three-way decision engine.

Reads  dataset/processed/{known_test,unknown_test}.parquet
        backend/models/{lgbm_classifier,ood_*} artifacts
Writes backend/models/decision_config.json
Writes reports/evaluation/decision_metrics.json + decision_distribution.png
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

from backend.ml.decision_engine import (
    DECISION_ABSTAIN,
    DECISION_LABEL,
    DECISION_REJECT,
    DecisionEngine,
)
from backend.ml.model import LightGBMAttackClassifier
from backend.ml.ood_detector import OODDetector

DATA_DIR = Path("dataset/processed")
MODEL_DIR = Path("backend/models")
REPORT_DIR = Path("reports/evaluation")

TARGET_LABEL_RATE = 0.90  # of OOD-passing known samples -> LABEL


def load_features(name: str):
    df = pd.read_parquet(DATA_DIR / name)
    return df.drop(columns=["attack_class"])


def decision_summary(decisions: pd.Series) -> dict:
    counts = decisions.value_counts().to_dict()
    n = len(decisions)
    return {
        "n": int(n),
        "label": int(counts.get(DECISION_LABEL, 0)),
        "abstain": int(counts.get(DECISION_ABSTAIN, 0)),
        "reject": int(counts.get(DECISION_REJECT, 0)),
        "label_pct": float(counts.get(DECISION_LABEL, 0) / n),
        "abstain_pct": float(counts.get(DECISION_ABSTAIN, 0) / n),
        "reject_pct": float(counts.get(DECISION_REJECT, 0) / n),
    }


def main() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Phase 6: Three-Way Decision Engine")
    print("=" * 60)

    # 1. Load components
    print("\n[1/4] Loading classifier, OOD detector, and test data...")
    clf = LightGBMAttackClassifier.load(str(MODEL_DIR / "lgbm_classifier.pkl"))
    detector = OODDetector.load(str(MODEL_DIR))
    X_known = load_features("known_test.parquet")
    X_unknown = load_features("unknown_test.parquet")
    print(f"  Known test:   {X_known.shape}")
    print(f"  Unknown test: {X_unknown.shape}")

    # 2. Build engine and calibrate confidence threshold
    print("\n[2/4] Calibrating confidence threshold...")
    engine = DecisionEngine(classifier=clf, ood_detector=detector)
    engine.calibrate_confidence_threshold(X_known, target_label_rate=TARGET_LABEL_RATE)
    engine.save_config(str(MODEL_DIR / "decision_config.json"))
    print(f"  OOD threshold:          {engine.ood_threshold:.4f}")
    print(f"  Confidence threshold:   {engine.confidence_threshold:.4f}")

    # 3. Evaluate decision distribution
    print("\n[3/4] Running decisions on test sets...")
    res_known = engine.decide(X_known)
    res_unknown = engine.decide(X_unknown)

    known_summary = decision_summary(res_known["decision"])
    unknown_summary = decision_summary(res_unknown["decision"])

    print("\n  Known test decisions:")
    for k in ("label", "abstain", "reject"):
        print(f"    {k.upper():<8} {known_summary[k]:>7,}  ({known_summary[k+'_pct']:.2%})")
    print("\n  Unknown test decisions:")
    for k in ("label", "abstain", "reject"):
        print(f"    {k.upper():<8} {unknown_summary[k]:>7,}  ({unknown_summary[k+'_pct']:.2%})")

    # Label accuracy among LABEL decisions on known data
    known_labels = pd.read_parquet(DATA_DIR / "known_test.parquet")["attack_class"]
    labeled = res_known["decision"] == DECISION_LABEL
    if labeled.sum() > 0:
        label_acc = (res_known.loc[labeled, "attack_class"].to_numpy()
                     == known_labels.loc[labeled].to_numpy()).mean()
    else:
        label_acc = float("nan")
    print(f"\n  Accuracy among LABEL decisions (known): {label_acc:.4f}")

    # Per-unknown-class breakdown
    y_unknown = pd.read_parquet(DATA_DIR / "unknown_test.parquet")["attack_class"]
    unknown_names = {7: "xss", 8: "scanning", 9: "mitm"}
    per_class = {}
    for cls_id, name in unknown_names.items():
        mask = (y_unknown == cls_id).to_numpy()
        if mask.sum() > 0:
            dec = res_unknown["decision"].to_numpy()[mask]
            per_class[name] = {
                "n": int(mask.sum()),
                "reject_pct": float((dec == DECISION_REJECT).mean()),
                "abstain_pct": float((dec == DECISION_ABSTAIN).mean()),
                "label_pct": float((dec == DECISION_LABEL).mean()),
            }

    # Plot decision distribution
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(3)
    width = 0.35
    ax.bar(x - width / 2, [known_summary["label_pct"], known_summary["abstain_pct"], known_summary["reject_pct"]],
           width, label="Known test", color="steelblue")
    ax.bar(x + width / 2, [unknown_summary["label_pct"], unknown_summary["abstain_pct"], unknown_summary["reject_pct"]],
           width, label="Unknown test", color="tomato")
    ax.set_xticks(x)
    ax.set_xticklabels(["LABEL", "ABSTAIN", "REJECT"])
    ax.set_ylabel("Proportion", fontsize=12)
    ax.set_title("Decision Distribution", fontsize=14, fontweight="bold")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "decision_distribution.png", dpi=300, bbox_inches="tight")
    plt.close()
    print(f"\n  Saved: {REPORT_DIR}/decision_distribution.png")

    # 4. Save metrics
    print("\n[4/4] Saving metrics...")
    metrics = {
        "ood_threshold": float(engine.ood_threshold),
        "confidence_threshold": float(engine.confidence_threshold),
        "target_label_rate": TARGET_LABEL_RATE,
        "known_test": known_summary,
        "unknown_test": unknown_summary,
        "label_accuracy_on_known": float(label_acc),
        "per_unknown_class": per_class,
        "sample_decisions": res_known.head(5)[
            ["attack_name", "confidence", "ood_score", "decision", "reason"]
        ].to_dict(orient="records"),
    }
    with open(REPORT_DIR / "decision_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"  Saved: {REPORT_DIR}/decision_metrics.json")

    print("\n" + "=" * 60)
    print("Decision Engine Complete")
    print("=" * 60)
    print(f"Config: backend/models/decision_config.json")
    print(f"Known:  {known_summary['label_pct']:.1%} LABEL | {known_summary['abstain_pct']:.1%} ABSTAIN | {known_summary['reject_pct']:.1%} REJECT")
    print(f"Unknown:{unknown_summary['reject_pct']:.1%} REJECT | {unknown_summary['abstain_pct']:.1%} ABSTAIN | {unknown_summary['label_pct']:.1%} LABEL")


if __name__ == "__main__":
    main()
