# DA-DCC-IDS - Simplified Project Plan
# Medium-Level Working Prototype

**Project Type:** Final-Year Engineering Prototype  
**Approach:** Practical, working system (not full research reproduction)  
**Last Updated:** December 11, 2026

---

## Project Objective

Build a functional IoT intrusion detection application that:
1. Analyzes network traffic CSV files
2. Classifies traffic as Normal or Known Attack types
3. Detects Unknown/Suspicious attacks (open-set detection)
4. Makes three-way decisions: LABEL, ABSTAIN, or REJECT
5. Provides a web dashboard for file upload and results visualization

---

## Simplified Approach

### What We WILL Build:
✅ LightGBM classifier for known attacks  
✅ Simplified open-set detection (3 signals: MSP, Mahalanobis, KNN)  
✅ Three-way decision engine  
✅ FastAPI backend with REST API  
✅ React dashboard with Tailwind CSS  
✅ SQLite database for prediction history  
✅ CSV upload and batch prediction  
✅ Results visualization and history  

### What We WON'T Build:
❌ Full 7-signal OOD system  
❌ Complex ensemble stacking (just LightGBM)  
❌ Leaf embeddings + SVD pipeline  
❌ ViM residual calculations  
❌ Device-specific Gaussians (7 distributions)  
❌ Temperature scaling calibration  
❌ Cross-dataset evaluation  
❌ Real-time network monitoring  

This is documented as a **simplified engineering implementation inspired by research**.

---

## Simplified Project Structure

```
DA-DCC-IDS/
│
├── .venv/                      # Virtual environment (already created)
│
├── backend/                    # FastAPI Backend
│   ├── app/
│   │   ├── main.py            # FastAPI app entry point
│   │   ├── config.py          # Configuration
│   │   ├── database.py        # SQLite connection
│   │   ├── models.py          # SQLAlchemy models
│   │   ├── schemas.py         # Pydantic schemas
│   │   └── routes/            # API endpoints
│   │       ├── health.py
│   │       ├── dataset.py
│   │       ├── prediction.py
│   │       ├── dashboard.py
│   │       ├── history.py
│   │       └── model_info.py
│   │
│   ├── ml/                    # ML Logic
│   │   ├── model.py          # LightGBM classifier
│   │   ├── ood_detector.py   # Simplified OOD detection
│   │   ├── decision_engine.py # Three-way decision
│   │   ├── preprocessor.py   # Data preprocessing
│   │   └── evaluator.py      # Model evaluation
│   │
│   ├── models/               # Saved models
│   │   ├── lgbm_classifier.pkl
│   │   ├── scaler.pkl
│   │   ├── ood_params.pkl
│   │   └── feature_names.json
│   │
│   ├── data/                 # Data processing
│   │   └── uploads/          # Uploaded CSV files
│   │
│   └── requirements.txt      # Python dependencies
│
├── frontend/                  # React Dashboard
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Dashboard pages
│   │   ├── services/         # API services
│   │   ├── utils/            # Utilities
│   │   ├── App.tsx           # Main app
│   │   └── main.tsx          # Entry point
│   │
│   ├── package.json
│   └── vite.config.ts
│
├── dataset/                   # Datasets
│   ├── raw/                  # Original TON_IoT CSV
│   └── processed/            # Processed data
│       ├── train.parquet
│       ├── test.parquet
│       ├── known_test.parquet
│       └── unknown_test.parquet
│
├── notebooks/                 # Jupyter notebooks
│   ├── 01_dataset_exploration.ipynb
│   ├── 02_preprocessing.ipynb
│   ├── 03_model_training.ipynb
│   └── 04_evaluation.ipynb
│
├── reports/                   # Generated reports
│   ├── eda/                  # EDA plots
│   ├── evaluation/           # Model metrics
│   └── confusion_matrix.png
│
├── docs/                      # Documentation
│   ├── INSTALLATION.md
│   ├── API_DOCUMENTATION.md
│   └── LIMITATIONS.md
│
├── database.db               # SQLite database
├── requirements.txt          # Python dependencies (root)
├── README.md                 # Project overview
└── PROJECT_PLAN.md          # This file
```

---

## Development Phases (Simplified)

### Phase 1: Project Setup ✅ COMPLETE
- Environment inspection
- Virtual environment created
- Dependencies installed
- Project structure created

### Phase 2: Dataset Analysis ✅ COMPLETE
- Load TON_IoT network CSV
- Basic EDA
- Identify classes and features
- Save processed data

### Phase 3: Data Preprocessing ✅ COMPLETE
- Simple preprocessing pipeline (`backend/ml/preprocessor.py`)
- Handle missing values (median impute numeric, "missing" fill categorical)
- Scale features (StandardScaler numeric, OrdinalEncoder categorical)
- Train/test split (stratified 80/20 on known classes)
- Separate known/unknown classes
- Outputs: `dataset/processed/{train,known_test,unknown_test,test}.parquet`,
  fitted artifacts in `backend/models/` (`preprocessor.pkl`, `feature_names.json`)
- Runner: `scripts/run_preprocessing.py`

### Phase 4: ML Model Training ✅ COMPLETE
- Train LightGBM classifier (7 known classes: normal + 6 attacks)
- Evaluate on test set — **99.61% accuracy** on 34k known-class test rows
- Save model — `backend/models/lgbm_classifier.pkl`, `class_names.json`,
  `feature_importances.csv`
- Metrics: `reports/evaluation/metrics.json`, `confusion_matrix.png`
- Code: `backend/ml/model.py`, runner `scripts/run_training.py`

### Phase 5: Simplified OOD Detection ✅ COMPLETE
- Implemented 3 OOD signals (`backend/ml/ood_detector.py`):
  1. Maximum Softmax Probability (MSP)
  2. Mahalanobis Distance (per-class Gaussians, Ledoit-Wolf)
  3. KNN Distance (k=5, 15k reference subsample)
- Signals normalized via p1/p99 bounds, averaged into OOD score [0,1]
- Threshold calibrated at 95% known acceptance → **0.6611**
- Results: **AUROC 0.9623**, unknown rejection **88.5%**
  - xss 82.2% | scanning 94.6% | mitm 93.3%
- Artifacts: `backend/models/ood_params.pkl`, `ood_reference.npy`,
  `ood_config.json`; metrics in `reports/evaluation/ood_metrics.json`
- Runner: `scripts/run_ood.py`

### Phase 6: Three-Way Decision Engine ✅ COMPLETE
- Implemented LABEL/ABSTAIN/REJECT logic (`backend/ml/decision_engine.py`)
- Configurable thresholds (`backend/models/decision_config.json`):
  - OOD threshold: 0.6611 (from Phase 5 calibration)
  - Confidence threshold: 1.0 (calibrated for 90% label rate on OOD-passing known)
- Per-sample decision explanations included in output
- Results on test sets:
  - Known: 85.5% LABEL | 9.5% ABSTAIN | 5.0% REJECT (label acc 100%)
  - Unknown: 88.5% REJECT | 10.9% ABSTAIN | 0.6% LABEL
- Metrics: `reports/evaluation/decision_metrics.json`, `decision_distribution.png`
- Runner: `scripts/run_decision.py`

### Phase 7: FastAPI Backend ✅ COMPLETE
- REST API created under `backend/app/` (main.py, config.py, state.py,
  database.py, schemas.py + 6 route modules)
- All endpoints implemented and verified live:
  - `GET /api/health`
  - `POST /api/dataset/upload`, `GET /api/dataset/info`
  - `POST /api/predict`, `POST /api/predict/batch` (CSV upload → decisions)
  - `GET /api/dashboard/{summary,attack-distribution,device-distribution,decision-distribution,timeline}`
  - `GET /api/history` (paginated + filters), `GET /api/history/{id}`
  - `GET /api/model/info`, `GET /api/model/metrics`
- Models loaded once at startup (`backend/app/state.py` lifespan)
- CORS enabled for React dev server
- SQLite persistence included (see Phase 8)

### Phase 8: SQLite Database ✅ COMPLETE (built with Phase 7)
- `datasets` + `predictions` tables in `database.db`
- Batch predictions stored with src_ip/dst_ip/proto metadata
- Dashboard aggregates + paginated/filtered history queries

### Phase 9: React Dashboard ✅ COMPLETE
- Scaffolded React + TypeScript + Vite + Tailwind CSS v4 (`frontend/`)
- Pages implemented:
  - Dashboard overview (stat cards, decision pie, attack bar, timeline)
  - Dataset upload → batch predict → results page with CSV download
  - Prediction history (filters: decision/attack/date + pagination)
  - Model evaluation (classification + OOD + decision metrics)
  - About (methodology, stack, limitations)
- API service layer (`src/services/api.ts`) + typed models (`src/types.ts`)
- Vite proxy `/api` → `127.0.0.1:8000`; `npm run build` passes

### Phase 10: Frontend-Backend Integration ✅ COMPLETE
- All API endpoints connected via `frontend/src/services/api.ts`
- Vite dev proxy `/api` → `127.0.0.1:8000` verified
- E2E test: 1,500-row mixed CSV (150/class, incl. xss/scanning/mitm)
  → 888 LABEL / 157 ABSTAIN / 455 REJECT — matches expected ~88%
  unknown rejection; results stored in DB and visible in history,
  dashboard charts, and timeline
- Verified: dataset upload, batch predict, single predict, history
  filters/pagination, dashboard aggregates, model info/metrics

### Phase 11: Testing & Bug Fixes ✅ COMPLETE
- Test suite: **31 tests, all passing** (~14s)
  - `tests/unit/` — preprocessor, decision engine, database (14 tests)
  - `tests/integration/` — FastAPI endpoints via TestClient (8 tests)
  - `tests/end_to_end/` — raw CSV → decision pipeline (3 tests)
- Bug fixes / optimizations:
  - Batch predict 10k rows: 49s → **5.2s** (~10x)
    - eliminated duplicate `predict_proba` call (proba passed through)
    - vectorized DB record building (`to_dict` vs `iterrows`)
- Edge cases covered: non-CSV rejection, unseen categories, missing
  values, empty results, pagination + filters
- Performance: ~2k rows/sec steady-state; 100MB upload cap; responses
  truncate to 1,000 rows

### Phase 12: Documentation & Delivery 📋 NEXT
- README with setup instructions
- API documentation
- Screenshots
- Known limitations

---

## Technology Stack

### Backend
- **Python:** 3.14.2
- **ML:** LightGBM, scikit-learn
- **API:** FastAPI, Uvicorn
- **Database:** SQLite + SQLAlchemy
- **Data:** Pandas, NumPy

### Frontend
- **Framework:** React + TypeScript
- **Build:** Vite
- **Styling:** Tailwind CSS
- **Charts:** Recharts
- **HTTP:** Axios
- **Icons:** Lucide React
- **Routing:** React Router

### Development
- **Notebooks:** Jupyter
- **Testing:** pytest
- **Environment:** CPU-only (no GPU required)

---

## Simplified ML Methodology

### Classification (Known Attacks)
```
Input Features → LightGBM Classifier → Class Probabilities
                                     → Predicted Class
```

**6 Known Classes:**
1. Normal
2. Backdoor
3. Injection
4. Password
5. DDoS
6. Ransomware

**Unknown Classes (for testing):**
7. XSS
8. Scanning

### Open-Set Detection (Simplified)

```
Test Sample
    ↓
┌───────────────────────┐
│  Signal 1: MSP        │ → Max class probability
│  Signal 2: Mahalanobis│ → Distance from training
│  Signal 3: KNN        │ → Distance to neighbors
└───────────────────────┘
    ↓
Normalize & Combine
    ↓
OOD Score (0-1)
```

**OOD Score Interpretation:**
- Low score (< threshold) → Likely unknown/unfamiliar
- High score (≥ threshold) → Likely known

### Three-Way Decision

```
Test Sample
    ↓
Calculate OOD Score
    ↓
Is OOD Score < OOD Threshold?
    YES → REJECT (Unknown/Suspicious)
    NO  ↓
    Get Classification Confidence
        ↓
    Is Confidence < Confidence Threshold?
        YES → ABSTAIN (Uncertain)
        NO  → LABEL (Predict Class)
```

**Example Decisions:**

1. **LABEL:**
   - OOD Score: 0.85 (high - seems familiar)
   - Confidence: 0.94 (high - sure about class)
   - Decision: LABEL as "DDoS"

2. **ABSTAIN:**
   - OOD Score: 0.75 (passes OOD check)
   - Confidence: 0.42 (low - not sure which class)
   - Decision: ABSTAIN

3. **REJECT:**
   - OOD Score: 0.23 (low - unfamiliar pattern)
   - Decision: REJECT (possible unknown attack)

---

## API Endpoints (Simplified)

### Health
- `GET /api/health` - Check API status

### Dataset
- `POST /api/dataset/upload` - Upload CSV file
- `GET /api/dataset/info` - Get dataset info

### Prediction
- `POST /api/predict` - Single prediction
- `POST /api/predict/batch` - Batch predictions from uploaded file

### Dashboard
- `GET /api/dashboard/summary` - Overall statistics
- `GET /api/dashboard/attack-distribution` - Attack types chart
- `GET /api/dashboard/device-distribution` - Device types chart
- `GET /api/dashboard/decision-distribution` - Decision counts
- `GET /api/dashboard/timeline` - Predictions over time

### History
- `GET /api/history` - List prediction history (paginated)
- `GET /api/history/{id}` - Get single prediction details

### Model
- `GET /api/model/info` - Model metadata
- `GET /api/model/metrics` - Evaluation metrics

---

## Dashboard Pages

### 1. Dashboard Overview
- Total traffic analyzed
- Known vs Unknown counts
- LABEL/ABSTAIN/REJECT counts
- Charts: Attack distribution, Device distribution, Decision distribution

### 2. Upload Dataset
- CSV file upload
- File validation
- Processing status
- Start prediction button

### 3. Prediction Results
- Results table with device, predicted class, confidence, OOD score, decision
- Summary statistics
- Download results as CSV

### 4. Prediction History
- Search and filter
- Date filtering
- Decision type filtering
- Pagination
- Click to view details

### 5. Model Evaluation
- Accuracy, Precision, Recall, F1-score
- Confusion matrix
- Model information

### 6. About Project
- Project overview
- Methodology explanation
- Technologies used
- Known limitations

---

## Key Simplifications Documented

### 1. OOD Detection
**Research Approach:** 7 signals (MSP, Device Mahalanobis, Energy, KNN, Raw Mahalanobis, Class Mahalanobis, ViM)  
**Our Approach:** 3 signals (MSP, Mahalanobis, KNN)  
**Reason:** Simpler, easier to understand, sufficient for prototype

### 2. Classification Model
**Research Approach:** Ensemble of LightGBM + XGBoost + CatBoost + Logistic Regression stacking  
**Our Approach:** Single LightGBM classifier  
**Reason:** Faster training, simpler deployment, good performance

### 3. Device-Aware Detection
**Research Approach:** 7 device-specific Gaussian distributions  
**Our Approach:** Global distribution (all devices combined)  
**Reason:** Simpler, may not have device labels in dataset

### 4. Calibration
**Research Approach:** Temperature scaling with separate calibration set  
**Our Approach:** Direct threshold tuning on validation set  
**Reason:** Simpler, adequate for prototype

### 5. Feature Engineering
**Research Approach:** 177 closed-set features, 52 open-set features  
**Our Approach:** Use available TON_IoT features with minimal engineering  
**Reason:** Dataset already has good features

---

## Known Limitations

1. **Simplified OOD Detection:** Uses 3 signals instead of 7
2. **No Ensemble:** Single LightGBM model instead of ensemble
3. **No Device-Specific Modeling:** Global model for all devices
4. **No Temperature Scaling:** Direct probability thresholds
5. **Single Dataset:** TON_IoT only (no cross-dataset evaluation)
6. **No Real-Time Monitoring:** CSV upload only
7. **Local Deployment:** Not designed for production scale
8. **SQLite:** Not suitable for high-concurrency scenarios

**All limitations are documented in the final deliverable.**

---

## Success Criteria

### Functional Requirements
✅ Load and preprocess TON_IoT dataset  
✅ Train classifier with >85% accuracy on known classes  
✅ Implement working OOD detection  
✅ Implement three-way decision engine  
✅ Build functional FastAPI backend  
✅ Build React dashboard with file upload  
✅ Store and display prediction history  
✅ Generate evaluation reports  

### Non-Functional Requirements
✅ Runs on CPU-only Windows machine  
✅ Uses <12 GB RAM  
✅ Clear code structure  
✅ Complete documentation  
✅ Working demo ready  

---

## Current Status

**Completed:**
- ✅ Phase 1: Project Setup
- ✅ Phase 2: Dataset Analysis (EDA reports in `reports/eda/`)
- ✅ Phase 3: Data Preprocessing (parquet splits in `dataset/processed/`)
- ✅ Phase 4: ML Model Training (LightGBM, 99.61% acc; `backend/models/lgbm_classifier.pkl`)
- ✅ Phase 5: Simplified OOD Detection (AUROC 0.9623; `backend/models/ood_params.pkl`)
- ✅ Phase 6: Three-Way Decision Engine (88.5% unknown REJECT; `backend/ml/decision_engine.py`)
- ✅ Phase 7: FastAPI Backend (all endpoints live; `backend/app/`)
- ✅ Phase 8: SQLite Database (`database.db`, datasets + predictions tables)
- ✅ Phase 9: React Dashboard (all 6 pages; Vite dev server + `/api` proxy)
- ✅ Phase 10: Frontend-Backend Integration (E2E verified with 1.5k mixed CSV)
- ✅ Phase 11: Testing & Bug Fixes (31 tests passing; batch 10k: 49s→5.2s)

**In Progress:**
- 📋 Phase 12: Documentation & Delivery

**Next Steps:**
- README setup instructions, API docs, screenshots
- Known limitations doc, troubleshooting guide

---

**Project Type:** Medium-Level Working Prototype  
**Timeline:** 12 Phases (simplified from 20)  
**Delivery:** Functional demo application with documentation

**Last Updated:** December 11, 2026
