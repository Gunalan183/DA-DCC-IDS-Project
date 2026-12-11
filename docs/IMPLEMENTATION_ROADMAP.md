# Implementation Roadmap — Paper-Faithful DA-DCC-IDS

Maps master-prompt phases to concrete work items. Existing simplified
prototype (`backend/ml/*`) stays live until the paper pipeline replaces it.

## Workstream A — Data layer (Phases 2–4)

| # | Deliverable | Files |
|---|---|---|
| A1 | Device-stamped merge of per-device TON_IoT CSVs | `src/data/merge_data.py`, `dataset_registry.py` |
| A2 | Preprocessing v2: 11-step chain (P1–P11) | `src/preprocessing/*.py` |
| A3 | Engineered features: open-set pool (~166) + closed-set pool (~177) | `src/features/*.py` |
| A4 | Open-set feature selection → 52 via binary-LGBM importance | `src/features/feature_selection.py` |
| A5 | Splits: open-set stratified 70/15/15 + closed-set burst-grouped (50-row bursts) re-aligned; unknown tune/eval 50/50 | `src/preprocessing/split_data.py` |

## Workstream B — Models (Phases 5–7)

| # | Deliverable | Files |
|---|---|---|
| B1 | Closed-set stack: LGBM+XGB+CB → LR meta-learner (18 meta-feats), per-class τ sweep | `src/closed_set/*.py` |
| B2 | Open-set backbone (LGBM ~2100 trees + XGB) + 300-tree leaf sampling | `src/open_set/backbone.py` |
| B3 | Leaf one-hot → TruncatedSVD d'=150 (var 0.896 target) | `src/open_set/leaf_svd.py` |
| B4 | Per-device Gaussians (7 devices, ε sweep → 1e-3), min-over-devices | `src/open_set/device_gaussians.py` |

## Workstream C — OOD + decision (Phases 8–10)

| # | Deliverable | Files |
|---|---|---|
| C1 | Seven signals: MSP, DeviceMah, Energy, KNN-50, RawMah(SVD50), ClassMah, ViM(PCA50) | `src/open_set/*.py` |
| C2 | Tuning-AUROC convex weights + pointwise-max anchor | `src/open_set/fusion.py` |
| C3 | Two-temperature scaling (audit) + selective-risk τ* | `src/decision/*.py` |
| C4 | Paper decision rule (18): REJECT/ABSTAIN/LABEL | `src/decision/decision_engine.py` |

## Workstream D — Evaluation & ops (Phases 11, 13, 17, 19, 20)

| # | Deliverable | Files |
|---|---|---|
| D1 | Metrics: AUROC20, FPR@95, selective risk, coverage, bootstrap CI (1000), McNemar, reliability diagrams | `src/evaluation/*.py`, `scripts/evaluate_research.py` |
| D2 | DB v2: PredictionScores(7 signals), ModelVersions, Experiments, AuditLogs (SQLite) | `backend/app/database.py` v2 |
| D3 | Resource monitor + chunked predict + perf report | `src/utils/resources.py`, `reports/performance/` |
| D4 | docs/ full set (15 docs) + deployment scripts | `docs/`, `scripts/` |
| D5 | Backend rewire to paper pipeline + frontend updates (7 signals display, single-predict form) | `backend/app/*`, `frontend/src/*` |

## Ordering & dependencies

1. A1 blocked on user's per-device CSVs → build code first, run when files land.
2. A2–A5 can run on current merged CSV with `device='unknown'` stub for
   pipeline testing; real device split once files arrive.
3. B1–C4 sequential (each consumes previous artifacts).
4. D1 after C4. D2–D5 parallel-ish at the end.

## Known deviations (documented, not hidden)

- Dataset is a single 44-col merged CSV (211k rows), not 7 per-device
  files (paper: 261k rows, 35 features) → class list, counts, and all
  absolute metrics will differ from paper.
- Exact 166/177 feature roster unavailable → implement described ops.
- DL baselines skipped (no torch) → documented limitation.
- IoT-23/N-BaIoT cross-dataset deferred pending downloads.
