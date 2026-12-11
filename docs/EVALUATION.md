# Evaluation Protocol

All metrics implemented in `src/evaluation/metrics.py`; headline numbers
land in `reports/research_metrics.json` after `scripts/train_research_models.py`.

## OOD detection (known test vs unknown eval)

| Metric | Definition |
|---|---|
| AUROC | `roc_auc_score` on fused OOD score |
| AUROC20 | partial AUC over FPR∈[0,0.2], normalised |
| FPR@95TPR | FPR at 95% TPR from ROC curve |
| Per-signal AUROC | each of the 7 signals individually |
| Bootstrap CI | 1000-resample percentile CI on AUROC |

## Calibration & decisions

| Metric | Definition |
|---|---|
| ECE | 15-bin expected calibration error on closed-set confidence |
| Selective risk | R(λ)=λ·risk_covered+(1−λ)·risk_rejected, λ=0.5, threshold sweep |
| Coverage | fraction of rows accepted (LABEL) at operating point |
| cAUROC | confidence-weighted pairwise AUROC |

## Classification

- Closed-set accuracy/F1 on burst-held-out test partition.
- McNemar test available for comparing two model variants.

## Ablations (run via config flags)

- w/o temporal features (open-set path already excludes them)
- w/o device one-hot (closed-set)
- per-signal leave-one-out fusion weights

## Reproducibility

- `split_manifest.json` stores exact row indices — re-runs are bit-stable.
- All seeds = 42; experiment rows in `experiments` table record config.
