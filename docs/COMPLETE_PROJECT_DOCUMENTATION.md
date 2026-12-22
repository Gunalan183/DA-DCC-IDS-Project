# DA-DCC-IDS — Complete Project Documentation

*Everything you need to understand, set up, and run this project on a new PC.*

---

## 1. Project Explanation

### What it is

**DA-DCC-IDS** (Open-Set IoT Intrusion Detection System) is a machine
learning application that analyses IoT network traffic and decides,
for every flow, whether it is:

- **LABEL** — confidently a *known* class (normal traffic or a known
  attack such as DDoS, ransomware, backdoor…), or
- **ABSTAIN** — probably a known class but with too little confidence
  to trust, or
- **REJECT** — likely an *unknown* attack the system has never seen.

The REJECT capability is the research contribution: instead of forcing
every input into one of the training classes (the weakness of ordinary
intrusion detectors), the system can say *"I don't know this — it's
probably something new."* That makes it an **open-set** detector.

### The problem it solves

Real IoT networks face constantly evolving attacks. A detector trained
today on DDoS, ransomware, and injection attacks will meet new attack
types tomorrow. A closed-set classifier silently mislabels those new
attacks as whatever known class looks closest — a dangerous failure.
DA-DCC-IDS detects this unfamiliarity explicitly and rejects the
sample, so analysts can investigate genuinely novel threats.

### Research foundation

The system is a faithful implementation of the methodology from the
IEEE Access paper *"Trustworthy Open-Set IoT Intrusion Detection Under
Temporal and Device Uncertainty."* The paper's full pipeline was
reproduced: dual feature paths, a stacked closed-set ensemble, leaf
embeddings with SVD compression, seven independent out-of-distribution
signals, weighted score fusion, and temperature calibration with a
published decision rule.

### Dataset

**TON_IoT** — a public IoT/IIoT network-traffic dataset. The project
uses a merged CSV (`train_test_network.csv`, 211,043 rows, ~40 usable
feature columns: packet sizes, counts, protocols, connection state,
DNS/SSL/HTTP fields, etc.).

- **Known classes (7):** normal, backdoor, injection, password, ddos,
  ransomware, dos
- **Held-out unknown classes (3):** xss, scanning, mitm — used only to
  *test* open-set detection, never to train it

### How a prediction is produced (conceptually)

1. A CSV of network flows is uploaded.
2. Rows are preprocessed exactly as during training (same scaler,
   same 52-feature open-set representation).
3. A large LightGBM model produces class probabilities **and** a
   150-dimensional "leaf embedding" per row — a fingerprint of which
   decision paths the ensemble took.
4. Seven independent signals measure how "familiar" the row is:
   max-class-probability, distance to per-device Gaussian models,
   energy, nearest-neighbour distance, two Mahalanobis distances, and
   a PCA-residual (ViM) score.
5. The signals are normalised and combined with weights learned from
   their individual detection power on a tuning set, with the
   device-aware distance acting as a veto.
6. Calibrated probabilities + the fused OOD score feed the decision
   rule: REJECT if OOD score > 0.588; ABSTAIN if confidence < 0.4623;
   otherwise LABEL with the per-class-threshold argmax.
7. Every decision — with all seven signal scores — is stored in SQLite
   for audit and shown on the dashboard.

---

## 2. Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| Language (ML) | Python 3.11+ (developed on 3.14) | All data/ML/serving code |
| Boosted trees | LightGBM, XGBoost, CatBoost | Base learners of the ensemble |
| Classical ML | scikit-learn, SciPy | SVD, PCA, Mahalanobis, KNN, calibration, metrics |
| Data | pandas, NumPy, PyArrow | DataFrames, sparse matrices, Parquet |
| API | FastAPI + Uvicorn + Pydantic | REST backend, validation, auto docs |
| Database | SQLite (stdlib `sqlite3`) | Prediction history, users, model registry, audit log |
| Frontend | React 18 + TypeScript + Vite | Dashboard SPA |
| Styling | Tailwind CSS v4 | Dark ops-console theme |
| Charts | Recharts | Donuts, bars, area charts |
| Icons | lucide-react | UI icons |
| HTTP | Axios | Frontend API client |
| Routing | React Router v6 | Page navigation |
| Testing | pytest + httpx | 31 backend/integration tests |
| Monitoring | psutil | CPU/RAM sampling utility |

Everything runs on **CPU** — no GPU required.

---

## 3. Folder Structure (with explanations)

```
Trustworthy Open-Set IoT/
│
├── train_test_network.csv          # Source TON_IoT dataset (211k rows)
├── *.pdf / paper_text.txt          # Research paper + extracted text
├── requirements.txt                # All Python dependencies
├── PROJECT_PLAN.md                 # Original 12-phase prototype plan
├── PROJECT_PROGRESS.md             # Progress tracker
│
├── src/                            # ★ Paper-faithful ML pipeline
│   │
│   ├── data/
│   │   ├── merge_data.py           # Merges per-device TON_IoT CSVs into
│   │   │                           #   one frame; stamps `device` from
│   │   │                           #   filename (fridge, garage_door,
│   │   │                           #   motion_light, weather_station,
│   │   │                           #   gps_tracker, thermostat, modbus);
│   │   │                           #   SHA-256 checksums + manifest.
│   │   │                           #   Fallback: stamps 'unknown_all'.
│   │   └── dataset_registry.py     # Inventories datasets, writes
│   │                               #   metadata/registry JSON
│   │
│   ├── preprocessing/              # Table-4 pipeline (P1–P11)
│   │   ├── labels.py               # Maps attack names → class ids;
│   │   │                           #   defines known/unknown sets and
│   │   │                           #   non-feature columns
│   │   ├── clean_data.py           # Drops constant columns; creates
│   │   │                           #   missingness indicator columns
│   │   │                           #   (miss_*) — missingness is
│   │   │                           #   structural per device, so it
│   │   │                           #   carries real signal
│   │   ├── missing_values.py       # Zero-impute numerics, "missing"
│   │   │                           #   string for categoricals
│   │   ├── device_encoding.py      # One-hot device columns
│   │   │                           #   (closed-set path ONLY)
│   │   ├── scaling.py              # FeatureScaler: StandardScaler +
│   │   │                           #   OrdinalEncoder — fit on the
│   │   │                           #   TRAIN partition only (no leakage)
│   │   ├── split_data.py           # Burst-grouped 70/15/15 split:
│   │   │                           #   50-row bursts stay inside one
│   │   │                           #   partition; unknown classes get a
│   │   │                           #   one-time 50/50 tune/eval split
│   │   ├── balancing.py            # Inverse-frequency class weights,
│   │   │                           #   attacks get a 3× boost
│   │   └── preprocessing_pipeline.py
│   │                               #   Orchestrates everything → writes
│   │                               #   all partitions + split manifest
│   │
│   ├── features/                   # Feature engineering (two paths)
│   │   ├── statistical_features.py # Per-row aggregates: mean, std,
│   │   │                           #   max, min, range, CV, entropy,
│   │   │                           #   top-variance column products,
│   │   │                           #   row z-score summaries
│   │   ├── temporal_features.py    # win5/win20 rolling mean/std,
│   │   │                           #   sequence change counters,
│   │   │                           #   inter-record delta stats —
│   │   │                           #   computed INSIDE burst blocks so
│   │   │                           #   nothing leaks across boundaries
│   │   ├── closed_set_features.py  # Full frame: base + device one-hot
│   │   │                           #   + statistical + temporal + miss_*
│   │   ├── open_set_features.py    # Compact frame: base + statistical
│   │   │                           #   ONLY (device/temporal excluded
│   │   │                           #   on purpose — the open-set path
│   │   │                           #   must not depend on them)
│   │   ├── feature_selection.py    # Binary LightGBM (known vs unknown)
│   │   │                           #   importance ranking → top 52 features
│   │   └── feature_schema.py       # Saves/validates exact feature
│   │                               #   order + params per track
│   │
│   ├── models/                     # The paper-faithful models
│   │   ├── closed_set_stack.py     # Stacked ensemble: LightGBM +
│   │   │                           #   XGBoost + CatBoost → logistic-
│   │   │                           #   regression meta-learner trained
│   │   │                           #   on 5-fold out-of-fold probs;
│   │   │                           #   per-class thresholds τ_c fitted
│   │   │                           #   on validation
│   │   ├── open_set_backbone.py    # 1000-tree LightGBM → leaf-index
│   │   │                           #   sparse one-hot matrix (300 sampled
│   │   │                           #   trees) → TruncatedSVD to 150 dims
│   │   ├── ood.py                  # All SEVEN OOD signals + their
│   │   │                           #   reference models (per-device and
│   │   │                           #   per-class Gaussians, KNN index,
│   │   │                           #   ViM PCA): MSP, DeviceMahalanobis,
│   │   │                           #   Energy, KNN-50, RawMahalanobis,
│   │   │                           #   ClassMahalanobis, ViM residual
│   │   ├── fusion.py               # Min-max normalisation per signal,
│   │   │                           #   chance-corrected weights
│   │   │                           #   w_j = max(0, AUROC_j − 0.5)/Σ,
│   │   │                           #   and the device-Mahalanobis anchor
│   │   │                           #   (max fusion, can veto "known")
│   │   └── calibration.py          # Temperature scaling (two
│   │                               #   temperatures: closed-set NLL and
│   │                               #   open-set logistic surrogate) +
│   │                               #   DecisionEngineV2 with the paper's
│   │                               #   τ_open = 0.588 / τ* = 0.4623
│   │
│   ├── evaluation/
│   │   └── metrics.py              # AUROC, AUROC20, FPR@95TPR, ECE (15
│   │                               #   bins), selective risk λ=0.5,
│   │                               #   cAUROC, 1000-sample bootstrap CIs,
│   │                               #   McNemar test
│   │
│   └── utils/
│       └── resource_monitor.py     # Background CPU/RAM/thread sampler
│                                   #   + chunked prediction helper
│
├── backend/                        # FastAPI application (serving layer)
│   ├── app/
│   │   ├── main.py                 # App entry: lifespan (DB init + model
│   │   │                           #   load), CORS, router registration
│   │   ├── config.py               # Paths, upload limits, API metadata
│   │   ├── state.py                # Loaded-model singletons used by routes
│   │   ├── schemas.py              # Pydantic request/response models
│   │   ├── database.py             # SQLite layer — stdlib sqlite3, no ORM:
│   │   │                           #   datasets, predictions,
│   │   │                           #   prediction_scores (7 OOD signals),
│   │   │                           #   users, model_versions, experiments,
│   │   │                           #   audit_logs
│   │   └── routes/
│   │       ├── health.py           # GET /api/health
│   │       ├── dataset.py          # POST /api/dataset/upload, /info
│   │       ├── prediction.py       # POST /api/predict (single),
│   │       │                       #   /predict/batch (CSV upload)
│   │       ├── dashboard.py        # /api/dashboard/* aggregates
│   │       ├── history.py          # /api/history (paginated + filters)
│   │       ├── model_info.py       # /api/model/info, /metrics
│   │       └── admin.py            # Model versions, experiments,
│   │                               #   audit log endpoints
│   │
│   ├── ml/                         # Prototype model stack (what the API
│   │   │                           #   currently serves):
│   │   ├── dataset_loader.py       # TON_IoT loader + class maps
│   │   ├── preprocessor.py         # Simple median-impute + scaling
│   │   ├── model.py                # Single LightGBM classifier
│   │   ├── ood_detector.py         # 3-signal OOD (MSP/Maha/KNN)
│   │   └── decision_engine.py      # LABEL/ABSTAIN/REJECT
│   │
│   ├── models/                     # Prototype .pkl artefacts
│   └── data/                       # SQLite DB + uploaded CSVs
│
├── frontend/                       # React dashboard (Vite + TS)
│   └── src/
│       ├── App.tsx                 # Route table
│       ├── main.tsx                # React entry point
│       ├── index.css               # Tailwind + scrollbar/animation CSS
│       ├── types.ts                # TypeScript interfaces for API data
│       ├── services/api.ts         # Axios client → /api endpoints
│       ├── components/
│       │   ├── Layout.tsx          # Sidebar nav + route-change
│       │   │                       #   progress bar + page animation
│       │   └── ui.tsx              # StatCard, Card, DecisionBadge
│       └── pages/
│           ├── Dashboard.tsx       # KPIs, decision donut, attack bars,
│           │                       #   volume chart, recent-decisions feed
│           ├── Upload.tsx          # Drag-drop CSV + staged pipeline UI
│           ├── Results.tsx         # Batch results table + CSV export
│           ├── History.tsx         # Filterable/paginated prediction log
│           ├── ModelEvaluation.tsx # Model card, metrics, decision matrix
│           └── About.tsx           # Project/methodology info
│
├── scripts/                        # Runnable pipeline scripts
│   ├── run_preprocessing.py        # Prototype preprocessing
│   ├── run_training.py             # Prototype LightGBM training
│   ├── run_ood.py                  # Prototype OOD fitting
│   ├── run_decision.py             # Prototype threshold calibration
│   ├── run_eda.py                  # Exploratory analysis + plots
│   ├── inspect_hardware.py         # CPU/RAM check
│   ├── verify_environment.py       # Dependency sanity check
│   └── train_research_models.py    # ★ Full paper pipeline trainer:
│                                   #   stack → backbone → OOD signals →
│                                   #   fusion → calibration → metrics
│
├── tests/                          # pytest suite (31 tests)
│   ├── unit/                       # Preprocessor, decision engine, DB
│   ├── integration/                # FastAPI endpoints via TestClient
│   └── end_to_end/                 # Raw CSV → decision pipeline
│
├── data/
│   ├── raw/TON_IoT/                # Per-device CSVs (to be supplied)
│   ├── interim/merged/             # ton_iot_merged.parquet + manifest
│   └── processed/research/         # Final feature partitions:
│       ├── closed_set/             #   train/validation/test (+meta)
│       ├── open_set/               #   train/val/test + unknown_tune/eval
│       └── split_manifest.json     #   exact row indices (reproducibility)
│
├── models/
│   ├── research/                   # Paper-faithful artefacts:
│   │   ├── closed_set_stack.pkl    #   ensemble + meta-learner + τ
│   │   ├── open_set_backbone.pkl   #   LGBM + leaf SVD
│   │   ├── ood_scorer.pkl          #   7 signal references
│   │   ├── ood_fusion.pkl          #   weights + normalisation bounds
│   │   ├── calibration.json        #   temperatures + thresholds
│   │   ├── *_scaler.pkl            #   fitted feature scalers
│   │   ├── *_schema.json           #   exact feature lists
│   │   └── open_set_feature_ranking.json
│   └── (prototype .pkl files)      #   backend/models/ artefacts
│
├── reports/                        # Generated outputs
│   ├── eda/                        # Dataset exploration plots
│   ├── evaluation/                 # Prototype metrics + confusion matrix
│   └── research_metrics.json       # ★ Paper-pipeline headline metrics
│
└── docs/                           # 15 documentation files (see §6)
```

---

## 4. Implemented Phases — Detailed Explanation

### Phase 1 — Environment & project setup
Created the Python virtual environment, installed all dependencies
(LightGBM, XGBoost, CatBoost, scikit-learn, pandas, FastAPI, etc.),
verified CPU-only operation, and scaffolded the repository structure.

### Phase 2 — Dataset analysis (EDA)
Loaded the TON_IoT CSV (211,043 rows), profile every column, charted
class distribution, known-vs-unknown balance, correlations, and
missingness. Output: `reports/eda/`.

### Phase 3 — Data preprocessing (prototype)
Built the first working pipeline: median-imputation for numerics,
"missing" fill + ordinal encoding for categoricals, standard scaling,
stratified 80/20 split into known/unknown partitions. Outputs:
`dataset/processed/{train,known_test,unknown_test,test}.parquet`.

### Phase 4 — Closed-set classifier (prototype)
Trained a single LightGBM on the 7 known classes → **99.61% accuracy**
on 34k held-out known rows. Saved model + feature importances.

### Phase 5 — OOD detection (prototype)
Three signals — Maximum Softmax Probability, per-class Mahalanobis
distance (Ledoit-Wolf covariance), KNN distance — normalised by
percentile bounds and averaged. Threshold calibrated at 95% known
acceptance → **AUROC 0.9623**, 88.5% unknown rejection.

### Phase 6 — Three-way decision engine (prototype)
LABEL / ABSTAIN / REJECT logic with calibrated thresholds and a human-
readable `reason` per decision. Verified: known 85.5% LABEL, unknown
88.5% REJECT.

### Phase 7 — FastAPI backend
Full REST API: health, dataset upload/info, single + batch
prediction (CSV → per-row decisions), dashboard aggregates, paginated
prediction history, model info/metrics. Models load once at startup.

### Phase 8 — SQLite persistence
`datasets` and `predictions` tables; batch results stored with
src_ip/dst_ip/proto metadata; dashboard queries aggregate the tables.

### Phase 9 — React dashboard
Six pages (Dashboard, Upload, Results, History, Model Evaluation,
About) with Recharts visualisations, filters, pagination, CSV export.

### Phase 10 — Frontend ↔ backend integration
End-to-end verified with a 1,500-row mixed CSV: decisions, history,
charts, and timeline all consistent (~88% unknown rejection observed).

### Phase 11 — Testing & performance
31 pytest tests pass (unit, API integration, end-to-end). Batch
inference optimised from 49 s → **5.2 s per 10k rows** by removing a
duplicate probability call and vectorising DB writes.

### Phases 3/4 (research track) — Paper-faithful data layer
Rebuilt preprocessing to match the paper's Table 4: constant-column
drops, missingness indicators, zero-imputation, device one-hot,
burst-grouped splits (50-row bursts never cross partitions), unknown
tune/eval split, train-only scaler fitting, and a persisted split
manifest with exact row indices.

### Phases 4–5 (research track) — Feature engineering
Two paths: a rich closed-set frame (~102 realised features incl.
statistical aggregates and temporal burst features) and a compact
open-set pool reduced to exactly **52 features** by binary-LGBM
importance selection — mirroring the paper's 166→52 step.

### Phase 5 (research track) — Closed-set stack
LightGBM + XGBoost + CatBoost base learners → logistic-regression
meta-learner trained on 5-fold out-of-fold probabilities; per-class
decision thresholds τ_c fitted on validation.

### Phase 6 (research track) — Open-set backbone
1000-tree LightGBM; leaf indices from 300 sampled trees form a sparse
one-hot matrix (~16k columns) compressed by TruncatedSVD to 150
dimensions — the paper's embedding trick.

### Phase 7 (research track) — Device-aware Gaussians
Per-device (and per-class) Mahalanobis Gaussian references fitted on
known-train leaf embeddings and SVD-50 raw features. Currently runs
with a single `unknown_all` device until per-device CSVs arrive.

### Phase 8 (research track) — Seven OOD signals
MSP, DeviceMahalanobis, Energy, KNN-50, RawMahalanobis,
ClassMahalanobis, ViM residual — each a separate scorer with fitted
references, all stored for audit.

### Phase 9 (research track) — Score fusion
Per-signal min-max normalisation, chance-corrected weights from
tuning-partition AUROCs (w_j = max(0, a_j − 0.5)/Σ), and a
pointwise-max anchor so device-Mahalanobis can veto a confident
"known" verdict.

### Phase 10 (research track) — Calibration & decision rule
Two temperatures fitted by NLL/logistic optimisation; the paper's
decision rule applied verbatim (τ_open = 0.588, τ* = 0.4623).

### Phase 11 (research track) — Evaluation suite
AUROC, AUROC20, FPR@95TPR, ECE(15), selective risk at λ=0.5, cAUROC,
1000-resample bootstrap CIs, McNemar test — all implemented in
`src/evaluation/metrics.py`.

### Phase 13 — Database entities
Added users, model_versions, prediction_scores (per-signal storage),
experiments, and audit_logs tables plus admin API routes.

### Phase 17 — Performance & monitoring
Resource monitor (CPU/RAM/thread sampling) and chunked inference so
large batches never materialise all embeddings at once.

### Phase 19 — Documentation
Fifteen documents in `docs/` covering analysis, architecture, API,
model card, data lineage, evaluation, limitations, security,
deployment, user guide, configuration, troubleshooting, installation,
and the project guide.

### Phase 20 — Deployment readiness
Fresh-setup instructions, Docker example, verification checklist —
see `docs/DEPLOYMENT.md`.

### Frontend redesign (post-plan)
Dashboard rebuilt as an ops console (KPI cards, decision donut with
persistent legend, attack bars, area chart, live-decisions feed),
Model Evaluation redesigned (architecture card, decision matrix),
Upload rebuilt (drag-and-drop + staged pipeline indicator), and a
global route-change progress bar + page-enter animation added.

---

## 5. Running the Project on a New PC

### Step 1 — Install prerequisites
- **Python 3.11 or newer** (3.14 tested) — from python.org, tick
  "Add to PATH"
- **Node.js 20+** — from nodejs.org (includes npm)
- ~8 GB free RAM for training; ~4 GB for serving only
- Git (to clone the repository)

### Step 2 — Get the code
```bash
git clone https://github.com/Gunalan183/DA-DCC-IDS-Project.git
cd DA-DCC-IDS-Project
```
(Or download the ZIP from GitHub and extract it.)

### Step 3 — Python environment
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS/Linux
pip install -r requirements.txt
```

### Step 4 — Frontend dependencies
```bash
cd frontend
npm install
cd ..
```

### Step 5 — Prepare data
The dataset file `train_test_network.csv` must sit in the project
root (it is git-ignored — copy it manually or regenerate via the merge
script if you have per-device TON_IoT files):
```bash
python -c "from src.data.merge_data import stamp_single_csv; stamp_single_csv('train_test_network.csv','data/interim/merged/ton_iot_merged.parquet')"
```
If you have the original **per-device** TON_IoT CSVs instead, use:
```bash
python -c "from src.data.merge_data import merge_device_csvs; merge_device_csvs('data/raw/TON_IoT','data/interim/merged/ton_iot_merged.parquet')"
```

### Step 6 — Preprocessing (~5 minutes)
```bash
python -m src.preprocessing.preprocessing_pipeline
```
Produces all feature partitions under `data/processed/research/` plus
split manifests and feature schemas under `models/research/`.

### Step 7 — Model training (~15–30 minutes)
```bash
python scripts/train_research_models.py
```
Trains the closed-set stack, open-set backbone, 7 OOD signal
references, fusion weights, and calibration; writes artefacts to
`models/research/` and metrics to `reports/research_metrics.json`.

> **Note:** the FastAPI backend currently serves the *prototype*
> models in `backend/models/` (already committed). To serve the
> paper-faithful models, run the prototype training scripts first
> (`scripts/run_preprocessing.py`, `run_training.py`, `run_ood.py`,
> `run_decision.py`) — those artefacts are needed by `backend/app`.

### Step 8 — Run the backend
Open a terminal in the project root with the venv activated:
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```
- API docs (interactive Swagger UI): http://localhost:8000/docs
- Health check: http://localhost:8000/api/health

### Step 9 — Run the frontend
Open a **second** terminal:
```bash
cd frontend
npm run dev
```
- Dashboard: http://localhost:5173
- The dev server proxies `/api` → `http://localhost:8000` automatically.

### Step 10 — Verify
- `GET /api/health` returns `"model_loaded": true`
- Upload a CSV on the Upload page → results appear on Results/History
- `reports/research_metrics.json` contains AUROC + decision stats

### Step 11 — Run tests (optional)
```bash
pytest tests/ -v
```

---

## 6. Commands Cheat Sheet

| Action | Command |
|---|---|
| Activate venv | `.venv\Scripts\activate` |
| Install deps | `pip install -r requirements.txt` |
| Frontend deps | `cd frontend && npm install` |
| Merge data | `python -c "from src.data.merge_data import stamp_single_csv; stamp_single_csv('train_test_network.csv','data/interim/merged/ton_iot_merged.parquet')"` |
| Preprocessing | `python -m src.preprocessing.preprocessing_pipeline` |
| Research training | `python scripts/train_research_models.py` |
| **Start backend** | `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000` |
| **Start frontend** | `cd frontend` then `npm run dev` |
| Build frontend | `cd frontend && npm run build` |
| Tests | `pytest tests/` |
| API docs | http://localhost:8000/docs |
| Dashboard | http://localhost:5173 |

---

## 7. Documentation Index (`docs/`)

| File | Contents |
|---|---|
| `RESEARCH_ANALYSIS.md` | Paper methodology extraction |
| `IMPLEMENTATION_ROADMAP.md` | Ordered work packages |
| `TRACEABILITY_MATRIX.md` | Paper requirement → code mapping |
| `ARCHITECTURE.md` | System diagram + deviations |
| `API_REFERENCE.md` | All REST endpoints |
| `MODEL_CARD.md` | Intended use + limitations |
| `DATA_LINEAGE.md` | Source → partition provenance |
| `EVALUATION.md` | Metric definitions + protocol |
| `LIMITATIONS.md` | Honest threats to validity |
| `SECURITY.md` | Prototype risks + hardening |
| `DEPLOYMENT.md` | Fresh-setup → production |
| `USER_GUIDE.md` | Dashboard usage |
| `CONFIGURATION.md` | All tunable constants |
| `TROUBLESHOOTING.md` | Common failures + fixes |
| `INSTALLATION_GUIDE.md` | Environment setup |
| `PROJECT_GUIDE.md` | Developer-focused build guide |
| **This file** | Complete project overview |

---

## 8. Known Limitations (honest summary)

1. **Device granularity** — the merged CSV lacks device labels, so
   device-aware signals currently use a single `unknown_all`
   partition; supplying per-device CSVs restores the full design.
2. **Feature-count gap** — 102 closed / 60→52 open features vs the
   paper's ~177/166→52, because the CSV exposes fewer raw columns.
3. **Threshold provenance** — τ_open and τ* are the paper's published
   values; re-deriving them on this dataset is a documented TODO.
4. **Prototype serving** — the API currently runs the simplified
   3-signal stack; the 7-signal research stack is trained but not yet
   wired into `/api`.
5. **Cross-dataset eval** — IoT-23/N-BaIoT generalisation not run.
6. **Prototype security** — permissive CORS, no auth on admin
   endpoints; see `docs/SECURITY.md` before real deployment.
