# Model Card — DA-DCC-IDS

## Intended use
Open-set IoT intrusion detection on TON_IoT network telemetry.
Three-way output: LABEL (known attack/normal), ABSTAIN (uncertain),
REJECT (likely unknown attack).

## Training data
- TON_IoT merged CSV (`train_test_network.csv`), 211,043 rows.
- Known classes (7): normal, backdoor, injection, password, ddos,
  ransomware, dos.
- Held-out unknown classes (3): xss, scanning, mitm.
- Split: burst-grouped 70/15/15 (train/val/test, burst=50 rows);
  unknown split 50/50 tune/eval. No burst crosses partitions.

## Architecture
- Closed-set: LightGBM + XGBoost + CatBoost → logistic-regression
  meta-learner on 5-fold OOF probabilities; per-class thresholds τ_c.
- Open-set backbone: LightGBM (1000 trees), leaf-index embeddings
  from 300 sampled trees → TruncatedSVD(150).
- OOD: 7 signals — MSP, per-device Mahalanobis, energy, KNN-50,
  raw-feature Mahalanobis, class Mahalanobis, ViM residual — fused by
  chance-corrected tuning AUROC weights with device-Mahalanobis anchor.
- Calibration: two temperatures (closed/open) + decision rule
  τ_open=0.588 (OOD), τ*=0.4623 (abstention).

## Known limitations
- Single-device fallback (`unknown_all`) until per-device CSVs provided;
  device-aware signals then use one Gaussian.
- Feature counts below paper targets (102 vs ~177 closed; pool 60 vs 166)
  due to fewer raw columns in the supplied CSV.
- Energy signal is mathematically degenerate for GBM probabilities
  (sums to 1); its fusion weight is ~0, consistent with the paper.
- Cross-dataset evaluation (IoT-23/N-BaIoT) not run — datasets absent.
- Thresholds τ_open/τ* are paper values, not re-derived on this data;
  see reports/research_metrics.json for realised metrics.

## Metrics
See `reports/research_metrics.json` (AUROC, per-signal AUROC, decision
distributions, temperatures, timings) — regenerated each training run.
