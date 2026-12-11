# Architecture — DA-DCC-IDS (paper-faithful)

Two-track pipeline mirroring the paper's dual-path design:

```
raw CSVs ──► merge_data (device stamping) ──► preprocessing_pipeline
                                                    │
        ┌───────────────────────────────────────────┤
        ▼                                           ▼
 closed_set frame (~102 feats)              open_set pool (60 → 52 feats)
 device one-hot + temporal/burst feats      statistical feats only
        │                                           │
        ▼                                           ▼
 ClosedSetStack                          OpenSetBackbone
 LGBM+XGB+CatBoost → LR meta              LGBM (1000 trees)
 + per-class τ_c                          leaf embeddings → TruncatedSVD(150)
        │                                           │
        │                              OODScorer: 7 signals
        │                              (MSP, DeviceMah, Energy, KNN-50,
        │                               RawMah, ClassMah, ViM)
        │                                           │
        │                              OoDFusion: chance-corrected weights
        │                              + cmaha anchor
        │                                           │
        └──────────────► DecisionEngineV2 ◄─────────┘
                  LABEL / ABSTAIN / REJECT
                  (τ_open=0.588, τ*=0.4623, T_closed, T_open)
```

## Layout

- `src/data/` — per-device CSV merge, checksums, manifests
- `src/preprocessing/` — labels, cleaning, missingness indicators,
  device encoding, scaling, burst-grouped splits, balancing
- `src/features/` — statistical + temporal feature builders, 52-feature
  selection, feature schemas
- `src/models/` — closed_set_stack, open_set_backbone, ood (7 signals),
  fusion, calibration/decision engine
- `src/evaluation/` — AUROC/AUROC20/FPR@95, ECE(15), selective risk,
  cAUROC, bootstrap CIs, McNemar
- `src/utils/` — resource monitor, chunked inference
- `backend/app/` — FastAPI + SQLite (stdlib sqlite3)
- `frontend/` — React + TS + Vite + Tailwind
- `scripts/` — pipeline + training runners
- `data/processed/research/` — partitioned feature frames + manifests
- `models/research/` — all artefacts + JSON manifests

## Documented deviations from the paper

1. Dataset CSV has 40 usable feature columns vs paper's 35 raw →
   engineered counts are 102 (closed) / 60→52 (open) instead of
   ~177 / 166→52. Selection target of 52 is preserved.
2. Single merged CSV → device='unknown_all'; per-device Gaussians
   degenerate to one partition until per-device files arrive.
3. Unknown classes are xss/scanning/mitm (paper: xss/scanning).
4. Closed set has 7 classes incl. `dos` (paper: 6).
5. No timestamps → `tf_dt_*` features use row-delta proxies.
