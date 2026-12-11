# Traceability Matrix — Paper Methodology → Implementation

Status legend: ✅ done · 🔄 in progress · ⬜ pending · ⚠️ deviation/blocker

| Paper ref | Methodology | Implementation | Test | Status |
|---|---|---|---|---|
| §III-A | 7 device types, device from filename | `src/data/merge_data.py` | `tests/unit/test_merge.py` | ⬜ needs per-device CSVs |
| §III-C Table 4 | 11-step preprocessing (merge→balance) | `src/preprocessing/pipeline.py` | `tests/unit/test_preprocessing_v2.py` | 🔄 |
| §III-C3 | Row stats + z-scores + pairwise products + entropy → 166 feats | `src/features/statistical_features.py` | `tests/unit/test_features.py` | 🔄 |
| §III-C3 | win5_*/win20_* rolling + seq_*_change10 (50-row bursts) → 177 | `src/features/temporal_features.py` | same | 🔄 |
| §III-C3/§IV-A | Open-set selection 166→52 binary-LGBM importance | `src/features/feature_selection.py` | same | ⬜ |
| §III-C1 | Open-set stratified 70/15/15; closed burst-grouped re-aligned; unknown 5044/5045 | `src/preprocessing/split_data.py` | `tests/unit/test_splits.py` | 🔄 |
| §V-A | LGBM depth8/leaves90/lr.05/n600 + XGB + CatBoost + LR stack, 18 meta-feats | `src/closed_set/*.py` | `tests/unit/test_closed_set.py` | ⬜ |
| §V-B | Per-class τ sweep [0.02,0.80] on validation | `src/closed_set/thresholds.py` | same | ⬜ |
| §IV-C3 | 300/2100 leaf sampling → one-hot ~16.1k → SVD d'=150 (var .896) | `src/open_set/leaf_svd.py` | `tests/unit/test_leaf_svd.py` | ⬜ |
| §IV-C4/Eq5-8 | 7 device Gaussians ε=1e-3, min-over-devices, range-norm, distance-oriented | `src/open_set/device_gaussians.py` | `tests/unit/test_gaussians.py` | ⬜ |
| §IV-C5 | 7 signals incl. Energy, KNN-50, RawMah(SVD50), ClassMah, ViM(PCA50) | `src/open_set/signals/*.py` | `tests/unit/test_signals.py` | ⬜ |
| §IV-C5/Eq10-11 | Tuning-AUROC convex weights + max-anchor | `src/open_set/fusion.py` | `tests/unit/test_fusion.py` | ⬜ |
| §IV-C6/Eq12-15 | Two-temperature NLL fit + ECE/MCE/Brier 15 bins | `src/decision/temperature_scaling.py` | `tests/unit/test_calibration.py` | ⬜ |
| §IV-C7/Eq16-17 | Selective risk λ∈{.1,.5,1}, cAUROC | `src/evaluation/selective.py` | `tests/unit/test_selective.py` | ⬜ |
| §IV-C8/Eq18 | Decision rule τ_open=.588, τ*=.4623 | `src/decision/decision_engine.py` | `tests/unit/test_decision_v2.py` | ⬜ |
| §V-A | AUROC20 interpolated, FPR@95, PR-AUC | `src/evaluation/metrics.py` | `tests/unit/test_metrics.py` | ⬜ |
| §V-G | 1000-iter bootstrap CI, paired McNemar | `src/evaluation/stats.py` | `tests/unit/test_stats.py` | ⬜ |
| §V-I | Temporal ablation (177→48) | `scripts/ablate_temporal.py` | — | ⬜ |
| §V-J | Device-label robustness 5 scenarios | `scripts/device_robustness.py` | — | ⬜ |
| §V-K | IoT-23/N-BaIoT replication + DL baselines | deferred | — | ⚠️ needs datasets + torch |
| §VI-C | Bundle size, latency, throughput | `src/utils/resources.py` + `reports/performance/` | `tests/unit/test_resources.py` | ⬜ |
| §III-C1 | Leakage audit (index/group/row disjoint, class coverage, unknown holdout) | `src/preprocessing/leakage_audit.py` | `tests/unit/test_leakage.py` | ⬜ |

## Current prototype → paper pipeline mapping

| Prototype (backend/ml) | Paper-faithful replacement |
|---|---|
| `preprocessor.py` (median+ordinal+scale) | `src/preprocessing/pipeline.py` v2 |
| `model.py` single LGBM | `src/closed_set/` stack |
| `ood_detector.py` 3 signals | `src/open_set/` 7 signals + fusion |
| `decision_engine.py` simple thresholds | `src/decision/` paper rule |
