"""
Open-set / classification metrics (paper §V).

Implemented:
  - AUROC, AUROC20 (Fawcett), FPR@95TPR
  - ECE with B=15 bins
  - selective risk R(lambda) and coverage at lambda=0.5
  - cAUROC (confidence-aware AUROC used in the paper's tables)
  - bootstrap percentile CIs (n_boot resamples)
  - McNemar test for two classifiers
"""

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve
from scipy import stats

N_BINS = 15
LAMBDA = 0.5


# ---------------------------------------------------------------- OOD ----
def auroc(y_true: np.ndarray, scores: np.ndarray) -> float:
    return float(roc_auc_score(y_true, scores))


def auroc20(y_true: np.ndarray, scores: np.ndarray) -> float:
    """AUROC at 20% FPR (paper 'AUROC20')."""
    fpr, tpr, _ = roc_curve(y_true, scores)
    # partial AUC normalised to [0,1] over FPR in [0, 0.2]
    mask = fpr <= 0.2
    if mask.sum() < 2:
        return float("nan")
    fpr_m, tpr_m = fpr[mask], tpr[mask]
    # ensure endpoint at exactly 0.2 via interpolation
    if fpr_m[-1] < 0.2:
        idx = np.searchsorted(fpr, 0.2)
        if idx < len(fpr):
            t20 = np.interp(0.2, fpr, tpr)
            fpr_m = np.append(fpr_m, 0.2)
            tpr_m = np.append(tpr_m, t20)
    pauc = np.trapezoid(tpr_m, fpr_m)
    return float(pauc / 0.2)


def fpr_at_tpr(y_true: np.ndarray, scores: np.ndarray, tpr_target: float = 0.95) -> float:
    fpr, tpr, _ = roc_curve(y_true, scores)
    idx = np.searchsorted(tpr, tpr_target)
    if idx >= len(fpr):
        return float(fpr[-1])
    return float(np.interp(tpr_target, tpr, fpr))


def ece(confidences: np.ndarray, correct: np.ndarray, n_bins: int = N_BINS) -> float:
    """Expected Calibration Error, B bins."""
    confidences = np.asarray(confidences, dtype=float)
    correct = np.asarray(correct, dtype=float)
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    n = len(confidences)
    for i in range(n_bins):
        m = (confidences > bins[i]) & (confidences <= bins[i + 1])
        if m.sum() == 0:
            continue
        ece += (m.sum() / n) * abs(confidences[m].mean() - correct[m].mean())
    return float(ece)


def selective_risk(confidences: np.ndarray, errors: np.ndarray,
                   lam: float = LAMBDA) -> tuple[float, float]:
    """
    Selective risk R(lam) = lam * risk_covered + (1-lam) * risk_rejected.
    Coverage = fraction accepted (confidence >= threshold chosen so that
    coverage = lam is NOT assumed; paper fixes lam=0.5 as risk weight and
    sweeps thresholds). We return (risk_at_best, coverage_at_best) over a
    threshold sweep, plus risk/coverage curves saved by caller.
    """
    conf = np.asarray(confidences, dtype=float)
    err = np.asarray(errors, dtype=float)
    thresholds = np.unique(np.quantile(conf, np.linspace(0, 1, 200)))
    best = (np.inf, 0.0, 0.0)
    for t in thresholds:
        keep = conf >= t
        cov = keep.mean()
        if cov == 0:
            continue
        risk_cov = err[keep].mean()
        risk_rej = err[~keep].mean() if (~keep).any() else 0.0
        r = lam * risk_cov + (1 - lam) * risk_rej
        if r < best[0]:
            best = (float(r), float(cov), float(t))
    return best[0], best[1]


def cauroc(y_true: np.ndarray, scores: np.ndarray,
           confidences: np.ndarray) -> float:
    """
    Confidence-weighted AUROC (paper cAUROC): weight each pairwise
    comparison by min(conf_i, conf_j) so confident errors dominate.
    Falls back to standard AUROC if degenerate.
    """
    y = np.asarray(y_true)
    s = np.asarray(scores)
    c = np.clip(np.asarray(confidences, dtype=float), 0, 1)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    # Vectorised pairwise comparison can be large; subsample if needed
    total = len(pos) * len(neg)
    if total > 4_000_000:
        rng = np.random.default_rng(42)
        pos = rng.choice(pos, 2000, replace=False)
        neg = rng.choice(neg, 2000, replace=False)
        total = len(pos) * len(neg)
    num = 0.0
    wsum = 0.0
    for i in pos:
        diff = s[i] - s[neg]
        wins = (diff > 0).astype(float) + 0.5 * (diff == 0)
        w = np.minimum(c[i], c[neg])
        num += float((wins * w).sum())
        wsum += float(w.sum())
    return float(num / wsum) if wsum > 0 else float("nan")


# ------------------------------------------------------- inference ----
def bootstrap_ci(metric_fn, y_true, scores, n_boot: int = 1000,
                 alpha: float = 0.05, seed: int = 42) -> dict:
    """Percentile bootstrap CI for a metric_fn(y, s) -> float."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y_true)
    s = np.asarray(scores)
    n = len(y)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        vals.append(metric_fn(y[idx], s[idx]))
    vals = np.array(vals)
    return {
        "point": float(metric_fn(y, s)),
        "ci_low": float(np.percentile(vals, 100 * alpha / 2)),
        "ci_high": float(np.percentile(vals, 100 * (1 - alpha / 2))),
        "n_boot": int(len(vals)),
    }


def mcnemar(y_true_a: np.ndarray, pred_a: np.ndarray,
            y_true_b: np.ndarray, pred_b: np.ndarray):
    """McNemar test between two classifiers on the same rows."""
    a_correct = (np.asarray(pred_a) == np.asarray(y_true_a))
    b_correct = (np.asarray(pred_b) == np.asarray(y_true_b))
    b01 = int(((~a_correct) & b_correct).sum())   # A wrong, B right
    b10 = int((a_correct & (~b_correct)).sum())   # A right, B wrong
    # continuity-corrected chi-square
    stat = (abs(b01 - b10) - 1) ** 2 / max(b01 + b10, 1)
    p = float(stats.chi2.sf(stat, 1))
    return {"b01": b01, "b10": b10, "chi2": float(stat), "p_value": p}
