# API Reference — DA-DCC-IDS backend

Base URL: `http://localhost:8000` — all endpoints under `/api`.

## Health

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Liveness + model load status |

## Dataset

| Method | Path | Description |
|---|---|---|
| POST | `/api/dataset/upload` | Upload CSV (multipart) |
| GET | `/api/dataset/info` | Uploaded dataset metadata |

## Prediction

| Method | Path | Description |
|---|---|---|
| POST | `/api/predict` | Single-row prediction `{features: {...}}` |
| POST | `/api/predict/batch` | Batch prediction on uploaded dataset |

Response fields: `attack_class`, `attack_name`, `confidence`,
`ood_score`, `decision` ∈ {LABEL, ABSTAIN, REJECT}, `reason`,
`prediction_id`.

## History

| Method | Path | Description |
|---|---|---|
| GET | `/api/history` | Paginated predictions (filters: decision, attack_name, date_from, date_to) |
| GET | `/api/history/{id}` | Single prediction record |

## Dashboard

| Method | Path | Description |
|---|---|---|
| GET | `/api/dashboard/summary` | Totals + decision/attack counts |
| GET | `/api/dashboard/attack-distribution` | Attack distribution |
| GET | `/api/dashboard/device-distribution` | Protocol-grouped distribution |
| GET | `/api/dashboard/decision-distribution` | LABEL/ABSTAIN/REJECT counts |
| GET | `/api/dashboard/timeline?days=30` | Daily prediction counts |

## Models, experiments, audit (Phase 13)

| Method | Path | Description |
|---|---|---|
| GET | `/api/model/info` | Active model metadata |
| GET | `/api/model/metrics` | Classification/OOD/decision metrics |
| GET | `/api/models/versions?track=` | Model version registry |
| POST | `/api/models/versions` | Register a model version |
| GET | `/api/experiments` | Experiment log |
| POST | `/api/experiments` | Create experiment |
| POST | `/api/experiments/{id}/finish` | Close experiment with metrics |
| GET | `/api/audit?limit=` | Audit log |

## Errors

Standard FastAPI error shape: `{"detail": "..."}`. 422 for schema
violations, 404 for missing resources, 500 for inference failures.
