# Configuration Reference

## Backend (`backend/app/config.py`)

| Setting | Default | Description |
|---|---|---|
| `DB_PATH` | `backend/data/app.db` | SQLite database file |
| `UPLOAD_DIR` | `backend/data/uploads` | CSV upload staging |
| `MODEL_DIR` | `backend/models` | Prototype model artefacts |

## Research pipeline constants

| Constant | Value | Location |
|---|---|---|
| `RANDOM_STATE` | 42 | all modules |
| Burst size | 50 rows | `src/preprocessing/split_data.py`, `temporal_features.py` |
| Split | 70/15/15 + unknown 50/50 | `split_data.py` |
| `N_LEAF_TREES` (T) | 300 | `src/models/open_set_backbone.py` |
| `N_ESTIMATORS` | 1000 | `src/models/open_set_backbone.py` |
| `SVD_DIM` (d') | 150 | `src/models/open_set_backbone.py` |
| `KNN_K` | 50 | `src/models/ood.py` |
| `VIM_DIM` / `RAW_SVD_DIM` | 50 | `src/models/ood.py` |
| Mahalanobis ε | 1e-3 | `src/models/ood.py` |
| `TAU_OPEN` | 0.588 | `src/models/calibration.py` |
| `TAU_STAR` | 0.4623 | `src/models/calibration.py` |
| ECE bins / λ | 15 / 0.5 | `src/evaluation/metrics.py` |

## Environment variables

- `DATABASE_URL`-style override not implemented (SQLite path is a
  constant) — set `DB_PATH` in `config.py` for non-default locations.
- Thread counts: LightGBM/XGBoost use `n_jobs=-1`; override per-model
  in `src/models/*.py` if needed (Phase 17 makes this configurable).
