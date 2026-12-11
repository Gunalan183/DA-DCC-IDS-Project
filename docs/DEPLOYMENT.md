# Deployment Guide

## Prerequisites

- Python 3.11+ (developed on 3.14), Node 20+
- ~8 GB RAM for training; ~4 GB for inference-only

## 1. Fresh setup

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

## 2. Data preparation

```bash
# Option A: per-device TON_IoT CSVs (paper-faithful, recommended)
python -c "from src.data.merge_data import merge_device_csvs; \
  merge_device_csvs('data/raw/TON_IoT', 'data/interim/merged/ton_iot_merged.parquet')"

# Option B: single merged CSV (device='unknown_all' fallback)
python -c "from src.data.merge_data import stamp_single_csv; \
  stamp_single_csv('train_test_network.csv','data/interim/merged/ton_iot_merged.parquet')"
```

## 3. Preprocessing + training

```bash
python -m src.preprocessing.preprocessing_pipeline   # ~5 min
python scripts/train_research_models.py               # ~15-30 min
```

Artefacts land in `models/research/` + `reports/research_metrics.json`.

## 4. Run services

```bash
# Backend (port 8000)
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000

# Frontend dev (port 5173, proxies /api -> :8000)
cd frontend && npm run dev

# Production frontend build
cd frontend && npm run build   # serve dist/ statically
```

## 5. Docker (optional)

```dockerfile
# backend
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 6. Verification checklist

- [ ] `GET /api/health` → `model_loaded: true`
- [ ] `POST /api/predict` returns LABEL/ABSTAIN/REJECT
- [ ] `reports/research_metrics.json` exists with AUROC + timings
- [ ] `models/research/` contains all .pkl/.json artefacts
- [ ] Dashboard loads at `http://localhost:5173`
- [ ] `pytest tests/` passes (prototype suite)
