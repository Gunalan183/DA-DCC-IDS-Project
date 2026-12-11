# DA-DCC-IDS — Complete Project Guide

*A guide for anyone building this project from scratch to the current state.*

---

## 1. What This Project Is

**DA-DCC-IDS** (Device-Aware Drift-Calibrated Classification — Intrusion
Detection System) is an **open-set IoT intrusion detection system**
implemented as a faithful reproduction of the methodology described in
the research paper *"Trustworthy Open-Set IoT Intrusion Detection Under
Temporal and Device Uncertainty"* (IEEE Access).

### The core problem it solves

Traditional intrusion detectors are **closed-set**: they can only
recognise attack classes seen during training. When a *new, unseen*
attack appears, they are forced to misclassify it as a known class —
dangerous in IoT networks where attack types evolve constantly.

DA-DCC-IDS adds an **open-set** layer on top of a strong closed-set
classifier. Every network flow receives one of **three decisions**:

| Decision | Meaning |
|---|---|
| **LABEL** | Confident prediction of a known class (normal or a known attack) |
| **ABSTAIN** | Known class but low calibrated confidence — flagged for review |
| **REJECT** | Likely an *unknown* attack — the system refuses to force a label |

The REJECT path is what makes it "open-set": unknown attacks are
detected and surfaced instead of silently misclassified.

### Research foundation

The system mirrors the paper's architecture:

- **Two-track feature pipeline** — a rich closed-set feature set
  (~177 features in the paper; 102 realised here) and a compact
  open-set set (166 → 52 features via importance selection).
- **Closed-set stack** — LightGBM + XGBoost + CatBoost base learners
  feeding a logistic-regression meta-learner, with per-class decision
  thresholds.
- **Open-set backbone** — a large LightGBM ensemble whose *leaf
  embeddings* (which leaf each tree assigns each row to) are compressed
  by TruncatedSVD into a dense representation.
- **Seven OOD signals** — MSP, device-aware Mahalanobis distance,
  energy, KNN distance, raw-feature Mahalanobis, class-conditional
  Mahalanobis, and ViM residual — fused with data-driven weights.
- **Calibration** — two temperature-scaling parameters and a published
  decision rule (τ_open = 0.588, τ* = 0.4623).

---

## 2. Tech Stack

| Layer | Technology | Why |
|---|---|---|
| Language (ML) | Python 3.11+ | Ecosystem for ML + serving |
| Gradient boosting | LightGBM, XGBoost, CatBoost | Paper's base learners; complementary biases |
| Classical ML | scikit-learn | SVD, PCA, Mahalanobis, KNN, calibration, metrics |
| Data handling | pandas, NumPy, SciPy, PyArrow (parquet) | Columnar feature frames, sparse matrices |
| API backend | FastAPI + Pydantic | Async REST, automatic OpenAPI docs, validation |
| Database | SQLite (stdlib `sqlite3`) | Zero-dependency, file-based, sufficient for prototype |
| Frontend | React 18 + TypeScript + Vite | Fast dev server, typed props |
| Styling | Tailwind CSS v4 | Utility-first dark theme |
| Charts | Recharts | React-native SVG charts |
| Icons | lucide-react | Consistent icon set |
| HTTP client | Axios | API service layer |
| Testing | pytest, httpx | Backend API + ML unit tests |

No ORM, no external DB server, no cloud services — everything runs
locally.

---

## 3. Repository File Structure

```
Trustworthy Open-Set IoT/
│
├── train_test_network.csv          # Source TON_IoT dataset (211k rows)
├── DA-DCC-IDS_*.pdf                # Research paper
├── paper_text.txt                  # Extracted paper text (reference)
│
├── src/                            # ★ Research-faithful pipeline (new)
│   ├── data/
│   │   ├── merge_data.py           # Merge per-device CSVs → one frame,
│   │   │                           #   stamp `device` from filename,
│   │   │                           #   SHA-256 checksums + manifest
│   │   └── dataset_registry.py     # Dataset metadata registry
│   │
│   ├── preprocessing/
│   │   ├── labels.py               # Known (7) / unknown (3) class maps
│   │   ├── clean_data.py           # Drop constants, missingness indicators
│   │   ├── missing_values.py       # Zero-impute numeric, "missing" for cat
│   │   ├── device_encoding.py      # One-hot device encoding (closed-set)
│   │   ├── scaling.py              # FeatureScaler: StandardScaler +
│   │   │                           #   OrdinalEncoder fit on TRAIN only
│   │   ├── split_data.py           # Burst-grouped 70/15/15 split +
│   │   │                           #   unknown tune/eval 50/50
│   │   ├── balancing.py            # Sample weights for class imbalance
│   │   └── preprocessing_pipeline.py  # Orchestrator → writes all
│   │                               #   partitions + manifests
│   │
│   ├── features/
│   │   ├── statistical_features.py # Row aggregates: mean/std/max/min,
│   │   │                           #   CV, entropy, top-variance products
│   │   ├── temporal_features.py    # win5/win20 rolling stats, seq change
│   │   │                           #   counters, tf_dt deltas (closed-set)
│   │   ├── closed_set_features.py  # Full frame: base + device one-hot
│   │   │                           #   + statistical + temporal + miss_*
│   │   ├── open_set_features.py    # Compact frame: base + statistical
│   │   │                           #   only (no device/temporal leakage)
│   │   ├── feature_selection.py    # Binary-LGBM importance → top 52
│   │   └── feature_schema.py       # Persisted feature order + params
│   │
│   ├── models/
│   │   ├── closed_set_stack.py     # LGBM+XGB+CatBoost → LR meta-learner,
│   │   │                           #   5-fold OOF stacking, per-class τ
│   │   ├── open_set_backbone.py    # LGBM 1000 trees → leaf-index sparse
│   │   │                           #   matrix (300 trees) → TruncatedSVD(150)
│   │   ├── ood.py                  # All 7 OOD signals + Gaussian/KNN/PCA refs
│   │   ├── fusion.py               # Chance-corrected AUROC weights +
│   │   │                           #   device-Mahalanobis anchor
│   │   └── calibration.py          # Two temperatures + LABEL/ABSTAIN/REJECT
│   │
│   ├── evaluation/
│   │   └── metrics.py              # AUROC, AUROC20, FPR@95, ECE(15),
│   │                               #   selective risk, cAUROC, bootstrap
│   │                               #   CIs, McNemar
│   │
│   └── utils/
│       └── resource_monitor.py     # CPU/RAM sampling + chunked inference
│
├── backend/                        # FastAPI application
│   ├── app/
│   │   ├── main.py                 # App factory, CORS, router registration
│   │   ├── config.py               # Paths, constants
│   │   ├── state.py                # Loaded model singletons
│   │   ├── schemas.py              # Pydantic request/response models
│   │   ├── database.py             # SQLite layer: predictions, datasets,
│   │   │                           #   users, model_versions,
│   │   │                           #   prediction_scores, experiments,
│   │   │                           #   audit_logs
│   │   └── routes/
│   │       ├── health.py           # /api/health
│   │       ├── dataset.py          # /api/dataset/upload, /info
│   │       ├── prediction.py       # /api/predict, /predict/batch
│   │       ├── dashboard.py        # /api/dashboard/* aggregates
│   │       ├── history.py          # /api/history (paginated, filtered)
│   │       ├── model_info.py       # /api/model/info, /metrics
│   │       └── admin.py            # /api/models/versions, /experiments,
│   │                               #   /audit (Phase 13 entities)
│   ├── ml/                         # Prototype models (simplified, kept for
│   │   │                           #   the working /api backend)
│   │   ├── dataset_loader.py       # TON_IoT loader + class maps
│   │   ├── preprocessor.py         # Simple imputation + encoding
│   │   ├── model.py                # Single LightGBM classifier
│   │   ├── ood_detector.py         # 3-signal OOD (MSP/Maha/KNN)
│   │   └── decision_engine.py      # LABEL/ABSTAIN/REJECT
│   ├── models/                     # Prototype .pkl artefacts
│   └── data/                       # SQLite DB + uploaded CSVs
│
├── frontend/                       # React dashboard
│   ├── src/
│   │   ├── App.tsx                 # Route table
│   │   ├── main.tsx                # Entry point
│   │   ├── index.css               # Tailwind + scrollbars + animations
│   │   ├── types.ts                # API TypeScript interfaces
│   │   ├── services/api.ts         # Axios service layer (/api proxy)
│   │   ├── components/
│   │   │   ├── Layout.tsx          # Sidebar nav + page-transition loader
│   │   │   └── ui.tsx              # StatCard, Card, DecisionBadge
│   │   └── pages/
│   │       ├── Dashboard.tsx       # KPI cards, decision donut, attack
│   │       │                       #   bars, volume area chart, recent feed
│   │       ├── Upload.tsx          # Drag-drop CSV, staged pipeline UI
│   │       ├── Results.tsx         # Batch results table + CSV export
│   │       ├── History.tsx         # Filterable/paginated prediction log
│   │       ├── ModelEvaluation.tsx # Model card, metrics, decision matrix
│   │       └── About.tsx           # Project info
│
├── scripts/
│   ├── run_preprocessing.py        # Prototype preprocessing runner
│   └── train_research_models.py    # ★ Full paper pipeline training:
│                                   #   stack → backbone → OOD → fusion →
│                                   #   calibration → metrics report
│
├── tests/                          # pytest suite (API + ML, 31 tests)
├── docs/                           # All documentation (see §7)
├── data/
│   ├── raw/TON_IoT/                # Per-device CSVs (pending from user)
│   ├── interim/merged/             # ton_iot_merged.parquet + manifest
│   └── processed/research/         # Final feature partitions +
│       ├── closed_set/             #   train/validation/test (+meta)
│       └── open_set/               #   + unknown_tune/unknown_eval
├── models/
│   ├── research/                   # Paper-faithful artefacts:
│   │   ├── closed_set_stack.pkl    #   stack, backbone+SVD, OOD scorer,
│   │   ├── open_set_backbone.pkl   #   fusion, calibration, schemas,
│   │   ├── ood_scorer.pkl          #   feature ranking, split manifest
│   │   ├── ood_fusion.pkl          #   → reports/research_metrics.json
│   │   ├── calibration.json        #
│   │   └── *_schema.json           #
│   └── (prototype .pkl files)      #
├── reports/                        # research_metrics.json, eval reports
├── requirements.txt
├── PROJECT_PLAN.md                 # Master plan tracker
└── PROJECT_PROGRESS.md             # Phase-by-phase progress log
```

---

## 4. Development Phases (How It Was Built)

### Phase A — Research analysis (before any code)

1. Obtained the IEEE paper PDF and extracted its text.
2. Produced three documents in `docs/`:
   - **RESEARCH_ANALYSIS.md** — dataset details, class splits, equations,
     thresholds, fusion weights, ablations.
   - **IMPLEMENTATION_ROADMAP.md** — ordered work packages mapped to
     paper sections.
   - **TRACEABILITY_MATRIX.md** — every paper requirement → code artefact.
3. Decided the stack: Python + LightGBM/XGBoost/CatBoost + FastAPI +
   React + SQLite.

### Phase B — Prototype (simplified end-to-end)

Built a working but simplified version first to validate the UX and
API:

- `backend/ml/` — single LightGBM classifier, 3-signal OOD
  (MSP + Mahalanobis + KNN), simple decision engine.
- `backend/app/` — FastAPI with dataset upload, single + batch
  prediction, history, dashboard aggregates.
- `frontend/` — React dashboard (6 pages).
- `tests/` — 31 passing tests; batch inference optimised to ~5 s / 10k
  rows.

This proved the plumbing works; it was then upgraded to be
paper-faithful.

### Phase C — Data foundation (`src/data`, `src/preprocessing`)

- `merge_data.py` — concatenates per-device TON_IoT CSVs and stamps a
  `device` column from filenames (fridge, garage_door, motion_light,
  weather_station, gps_tracker, thermostat, modbus). Until per-device
  files arrive, a fallback stamps `unknown_all`.
- Label mapping — 7 known classes (normal, backdoor, injection,
  password, ddos, ransomware, dos) and 3 held-out unknowns (xss,
  scanning, mitm).
- Cleaning — constant-column removal, **missingness indicators**
  (missingness is structural per device, so it carries signal), zero
  imputation for numerics, "missing" for categoricals.
- **Burst-grouped splitting** — rows are grouped into 50-row bursts
  within (device, class); whole bursts go to one partition so temporal
  features never leak across train/val/test. Unknown classes split
  once into tune/eval halves.
- `FeatureScaler` — StandardScaler + OrdinalEncoder, **fit on the
  training partition only** (no leakage).

### Phase D — Feature engineering (`src/features`)

Two deliberately different feature paths, matching the paper:

- **Closed-set frame** (~102 features realised): raw features + device
  one-hot + row statistics (mean/std/max/min/CV/entropy/top-variance
  products) + temporal features (win5/win20 rolling stats, sequence
  change counters, inter-record deltas) + missingness indicators.
- **Open-set pool → 52 features**: raw + row statistics + missingness
  only — *no* device or temporal features — then a binary LightGBM
  importance filter selects the top 52, fit on train + unknown-tune
  only.
- `FeatureSchema` persists exact column order and parameters so every
  model consumes identical inputs.

Output: `data/processed/research/{closed_set,open_set}/{train,
validation,test,unknown_tune,unknown_eval}.parquet` + a
`split_manifest.json` recording exact row indices for reproducibility.

### Phase E — Model training (`src/models`, `scripts/train_research_models.py`)

1. **ClosedSetStack** — three base learners (LightGBM, XGBoost,
   CatBoost) produce probabilities; a logistic-regression meta-learner
   is trained on 5-fold out-of-fold predictions; per-class thresholds
   τ_c are fitted on validation.
2. **OpenSetBackbone** — a 1000-tree LightGBM; leaf indices from 300
   sampled trees form a sparse one-hot matrix (~16k columns) compressed
   by TruncatedSVD to 150 dimensions.
3. **OODScorer** — fits seven signal references on known-train data:
   - MSP: negative max class probability
   - DeviceMahalanobis: per-device Gaussian on leaf embeddings,
     minimum distance over devices
   - Energy: logit energy (T=1)
   - KNN: distance to 50th nearest neighbour of L2-normalised leaf
     embeddings
   - RawMahalanobis: per-device Gaussian on SVD(50) of raw features
   - ClassMahalanobis: per-class Gaussian on leaf embeddings
   - ViM: residual norm outside the top-50 PCA subspace
4. **OoDFusion** — per-signal min-max normalisation, chance-corrected
   weights `w_j = max(0, AUROC_j − 0.5)/Σ`, and an anchor so the
   device-Mahalanobis score can veto a confident "known" verdict.
5. **Calibration** — `fit_temperature` minimises NLL for the closed-set
   probabilities; a logistic surrogate calibrates the open-set score;
   `DecisionEngineV2` applies τ_open = 0.588 (reject) and τ* = 0.4623
   (abstain).

All artefacts + JSON manifests → `models/research/`; headline metrics
→ `reports/research_metrics.json`.

### Phase F — Evaluation (`src/evaluation`)

Implemented the paper's metric suite: AUROC, AUROC20 (partial AUC),
FPR@95TPR, ECE with 15 bins, selective risk at λ = 0.5, cAUROC,
1000-sample bootstrap confidence intervals, and the McNemar test.

### Phase G — Backend upgrade (Phase 13 entities)

- SQLite schema extended with `users`, `model_versions`,
  `prediction_scores` (stores all 7 OOD signals per prediction),
  `experiments`, `audit_logs`.
- New `admin.py` routes expose the registry: model versions,
  experiments lifecycle, audit log.

### Phase H — Performance & ops (Phase 17)

- `resource_monitor.py` — background CPU/RAM/thread sampling and a
  `chunked_predict` helper so large frames never materialise all leaf
  blocks at once.

### Phase I — Frontend redesign

- Dashboard: KPI cards with progress bars, decision donut with
  always-visible legend chips, top-attack bars, area-chart volume,
  recent-decisions feed, model-status pill.
- Model Evaluation: architecture spec card, per-class chart,
  unknown-rejection bars, decision matrix.
- Upload: drag-and-drop zone, staged pipeline indicator, processing
  states.
- Global: top progress bar + fade-in animation on every route change.

### Phase J — Documentation & deployment

`docs/` now contains ~15 documents: research analysis, architecture,
API reference, model card, data lineage, evaluation protocol,
limitations, security, deployment, user guide, configuration,
troubleshooting, installation — plus this guide.

---

## 5. How the Inference Path Works (End to End)

1. User uploads a TON_IoT-format CSV → `/api/dataset/upload` registers it.
2. `/api/predict/batch` loads rows, applies the saved `FeatureScaler`,
   builds the open-set 52-feature frame.
3. `OpenSetBackbone` produces class probabilities and 150-d leaf
   embeddings.
4. `OODScorer` computes all 7 OOD signals per row.
5. `OoDFusion` normalises, weights, and anchors them into one OOD score.
6. `ClosedSetStack` produces calibrated class probabilities.
7. `DecisionEngineV2` applies the paper's rule:
   - OOD score > 0.588 → **REJECT**
   - confidence < 0.4623 → **ABSTAIN**
   - else **LABEL** with `argmax p(y=k|x)/τ_k`
8. Every prediction + its 7 signal scores are written to SQLite for
   audit; the dashboard reads aggregates.

---

## 6. Key Design Decisions & Deviations

| Decision | Rationale |
|---|---|
| SQLite instead of PostgreSQL | Zero-install prototype; schema is portable |
| `unknown_all` device fallback | Per-device CSVs pending; machinery is general |
| 52 open-set features kept | Matches paper's selection target exactly |
| Feature counts 102/60 vs paper's ~177/166 | Source CSV exposes fewer raw columns; documented |
| Unknowns = {xss, scanning, mitm} | Dataset reality vs paper's {xss, scanning} |
| Paper thresholds reused | τ_open/τ* applied as published; re-derivation TODO |
| Energy signal ≈ 0 weight | Degenerate for GBM probabilities — same as paper |

---

## 7. Documentation Index (`docs/`)

| File | Contents |
|---|---|
| `RESEARCH_ANALYSIS.md` | Paper methodology extraction |
| `IMPLEMENTATION_ROADMAP.md` | Ordered work packages |
| `TRACEABILITY_MATRIX.md` | Paper requirement → code mapping |
| `ARCHITECTURE.md` | System diagram + layout + deviations |
| `API_REFERENCE.md` | All REST endpoints |
| `MODEL_CARD.md` | Intended use, training data, limitations |
| `DATA_LINEAGE.md` | Source → partition provenance |
| `EVALUATION.md` | Metric definitions + protocol |
| `LIMITATIONS.md` | Honest threats to validity |
| `SECURITY.md` | Prototype risks + hardening checklist |
| `DEPLOYMENT.md` | Fresh-setup → production steps |
| `USER_GUIDE.md` | Dashboard usage |
| `CONFIGURATION.md` | All tunable constants |
| `TROUBLESHOOTING.md` | Common failures + fixes |
| `INSTALLATION_GUIDE.md` | Environment setup |
| `PROJECT_GUIDE.md` | **This file** |

---

## 8. Reproducing From Scratch

```bash
# 1. Environment
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements.txt
cd frontend && npm install && cd ..

# 2. Data (choose one)
#    a) per-device CSVs (paper-faithful):
python -c "from src.data.merge_data import merge_device_csvs; \
  merge_device_csvs('data/raw/TON_IoT','data/interim/merged/ton_iot_merged.parquet')"
#    b) single merged CSV (fallback):
python -c "from src.data.merge_data import stamp_single_csv; \
  stamp_single_csv('train_test_network.csv','data/interim/merged/ton_iot_merged.parquet')"

# 3. Preprocessing (~5 min)
python -m src.preprocessing.preprocessing_pipeline

# 4. Training (~15–30 min)
python scripts/train_research_models.py

# 5. Serve
uvicorn backend.app.main:app --port 8000          # API
cd frontend && npm run dev                        # UI → :5173
```

Expected artefacts: `models/research/*` (models + manifests),
`reports/research_metrics.json` (AUROC, decision distributions,
temperatures, timings), `data/processed/research/*` (feature
partitions).

---

## 9. What's Next (Known Gaps)

1. **Per-device TON_IoT CSVs** — restores true 7-device Gaussians.
2. **Threshold re-derivation** — fit τ_open/τ* on this dataset's tune
   split rather than reusing paper values.
3. **Wire research models into the API** — backend currently serves the
   prototype stack; add a router that loads `models/research/`.
4. **Cross-dataset eval** — IoT-23 / N-BaIoT generalisation.
5. **Auth + hardening** — users table exists; add middleware before any
   non-local deployment (see `docs/SECURITY.md`).
6. **Real-time ingestion** (optional Phase 18) — Zeek/flow streaming.
