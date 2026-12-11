"""
Train the paper-faithful model stack (Phases 5-10).

Reads data/processed/research/{closed_set,open_set}/*.parquet produced by
src/preprocessing/preprocessing_pipeline.py and writes artefacts to
models/research/ plus a metrics report to reports/.

Usage: .venv/Scripts/python scripts/train_research_models.py
"""

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.closed_set_stack import ClosedSetStack
from src.models.open_set_backbone import OpenSetBackbone
from src.models.ood import OODScorer, SIGNAL_NAMES
from src.models.fusion import OoDFusion
from src.models.calibration import CalibratedScorer, DecisionEngineV2, TAU_OPEN, TAU_STAR
from src.preprocessing.labels import KNOWN_CLASSES, UNKNOWN_CLASSES, CLASS_NAMES

DATA = ROOT / "data/processed/research"
MODELS = ROOT / "models/research"
REPORTS = ROOT / "reports"
RANDOM_STATE = 42


def load_partition(track: str, name: str):
    X = pd.read_parquet(DATA / track / f"{name}.parquet")
    meta = pd.read_parquet(DATA / track / f"{name}_meta.parquet")
    return X, meta


def main():
    t0 = time.time()
    MODELS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    metrics = {"timings": {}, "config": {"seed": RANDOM_STATE}}

    known_classes = np.array(sorted(KNOWN_CLASSES.values()))
    class_names = {v: k for k, v in {**KNOWN_CLASSES, **UNKNOWN_CLASSES}.items()}

    # ---------------- Phase 5: closed-set stack ----------------
    print("\n=== Phase 5: closed-set stack (LGBM+XGB+CatBoost -> LR) ===")
    Xtr, mtr = load_partition("closed_set", "train")
    Xva, mva = load_partition("closed_set", "validation")
    Xte, mte = load_partition("closed_set", "test")

    stack = ClosedSetStack(known_classes)
    stack.fit(Xtr, mtr["attack_class"].to_numpy(),
              X_val=Xva, y_val=mva["attack_class"].to_numpy())
    stack.save(str(MODELS))

    pred_tr = stack.predict(Xtr)
    acc_tr = (pred_tr == mtr["attack_class"].to_numpy()).mean()
    pred_va = stack.predict(Xva)
    acc_va = (pred_va == mva["attack_class"].to_numpy()).mean()
    pred_te = stack.predict(Xte)
    acc_te = (pred_te == mte["attack_class"].to_numpy()).mean()
    metrics["closed_set"] = {"train_acc": float(acc_tr), "val_acc": float(acc_va),
                             "test_acc": float(acc_te),
                             "tau": stack.tau.tolist()}
    print(f"  acc train={acc_tr:.4f} val={acc_va:.4f} test={acc_te:.4f}")
    metrics["timings"]["closed_set"] = time.time() - t0

    # ---------------- Phase 6: open-set backbone ----------------
    print("\n=== Phase 6: open-set backbone + leaf embeddings + SVD ===")
    Otr, Otr_m = load_partition("open_set", "train")
    ova, ova_m = load_partition("open_set", "validation")
    ote, ote_m = load_partition("open_set", "test")
    outune, outune_m = load_partition("open_set", "unknown_tune")
    oueval, oueval_m = load_partition("open_set", "unknown_eval")

    backbone = OpenSetBackbone(known_classes)
    backbone.fit(Otr, Otr_m["attack_class"].to_numpy())
    backbone.save(str(MODELS))
    metrics["open_set_backbone"] = {
        "n_trees": backbone.n_trees_used,
        "n_leaf_trees": int(len(backbone.tree_indices)),
        "svd_input_dim": backbone.svd_input_dim,
        "svd_dim": int(backbone.svd.n_components_),
        "explained_variance": backbone.explained_variance,
    }
    metrics["timings"]["backbone"] = time.time() - t0

    # ---------------- Phase 7+8: OOD signals ----------------
    print("\n=== Phases 7-8: device Gaussians + seven OOD signals ===")
    ood = OODScorer()
    ood.fit(backbone, Otr, Otr_m["attack_class"].to_numpy(),
            Otr_m["device"].astype(str).to_numpy())
    ood.save(str(MODELS))

    # Signals on tuning partitions: known=validation, unknown=unknown_tune
    sig_val = ood.score(backbone, ova, ova_m["device"].astype(str).to_numpy())
    sig_utune = ood.score(backbone, outune, outune_m["device"].astype(str).to_numpy())
    sig_test = ood.score(backbone, ote, ote_m["device"].astype(str).to_numpy())
    sig_ueval = ood.score(backbone, oueval, oueval_m["device"].astype(str).to_numpy())
    metrics["timings"]["ood_fit"] = time.time() - t0

    # ---------------- Phase 9: fusion ----------------
    print("\n=== Phase 9: weighted fusion + anchor ===")
    fusion = OoDFusion(SIGNAL_NAMES)
    fusion.fit(sig_val, sig_utune)
    fusion.save(str(MODELS))
    metrics["fusion"] = {"weights": dict(zip(SIGNAL_NAMES, fusion.weights.tolist())),
                         "tuning_aurocs": fusion.aurcs}

    fused_val = fusion.score(sig_val)
    fused_utune = fusion.score(sig_utune)
    fused_test = fusion.score(sig_test)
    fused_ueval = fusion.score(sig_ueval)

    # ---------------- Phase 10: calibration + decision ----------------
    print("\n=== Phase 10: temperature scaling + decision rule ===")
    cal = CalibratedScorer()
    # Closed-set temperature on validation probs/labels
    p_val_cs = stack.predict_proba(Xva)
    cal.fit_closed(p_val_cs, mva["attack_class"].to_numpy(), known_classes)
    cal.fit_open(fused_val, fused_utune)
    cal.save(str(MODELS))

    engine = DecisionEngineV2(known_classes, stack.tau, cal,
                              tau_open=TAU_OPEN, tau_star=TAU_STAR)
    # Open-set probs come from backbone (aligned to known_classes)
    p_ose_test = backbone.probs(ote)
    dec_test, lab_test, conf_test = engine.decide(p_ose_test, fused_test)
    p_ose_ue = backbone.probs(oueval)
    dec_ue, lab_ue, conf_ue = engine.decide(p_ose_ue, fused_ueval)

    metrics["calibration"] = {"t_closed": cal.t_closed, "t_open": cal.t_open,
                              "tau_open": TAU_OPEN, "tau_star": TAU_STAR}
    metrics["timings"]["total"] = time.time() - t0

    # ---------------- Phase 11-lite: headline metrics ----------------
    print("\n=== Headline metrics ===")
    from sklearn.metrics import roc_auc_score

    # OOD AUROC: known=test vs unknown=unknown_eval
    y_ood = np.concatenate([np.zeros(len(fused_test)), np.ones(len(fused_ueval))])
    s_ood = np.concatenate([fused_test, fused_ueval])
    auroc = roc_auc_score(y_ood, s_ood)
    metrics["ood_auroc_test_vs_unknown_eval"] = float(auroc)

    # Decision distribution
    for name, dec, lab, conf, meta in [
        ("known_test", dec_test, lab_test, conf_test, ote_m),
        ("unknown_eval", dec_ue, lab_ue, conf_ue, oueval_m),
    ]:
        vc = pd.Series(dec).value_counts(normalize=True).to_dict()
        metrics[f"decision_{name}"] = {k: float(v) for k, v in vc.items()}
        print(f"  {name}: {vc}")

    # Per-signal AUROC on eval
    sig_eval_both = pd.concat([sig_test, sig_ueval], ignore_index=True)
    per_sig = {}
    for s in SIGNAL_NAMES:
        try:
            per_sig[s] = float(roc_auc_score(y_ood, sig_eval_both[s].to_numpy()))
        except ValueError:
            per_sig[s] = None
    metrics["per_signal_auroc_eval"] = per_sig
    print(f"  OOD AUROC (test vs unknown_eval): {auroc:.4f}")
    for s, a in per_sig.items():
        print(f"    {s:<10} {a}")

    with open(REPORTS / "research_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    # Save fused score frames for the API layer
    fused_test.to_frame("ood_score").to_parquet(MODELS / "ood_scores_test.parquet")

    print(f"\nDone in {time.time()-t0:.0f}s. Artefacts in {MODELS}")
    print(f"Metrics: {REPORTS/'research_metrics.json'}")


if __name__ == "__main__":
    main()
