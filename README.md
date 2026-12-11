# DA-DCC-IDS: IoT Intrusion Detection System

**A Medium-Level Working Prototype Inspired by Research**

[![Python 3.14+](https://img.shields.io/badge/python-3.14+-blue.svg)](https://www.python.org/downloads/)
[![React](https://img.shields.io/badge/react-18+-61DAFB.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/fastapi-0.1+-009688.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## 🎯 Project Overview

DA-DCC-IDS is a **functional IoT intrusion detection prototype** for a final-year engineering project. It's inspired by research on open-set detection but implements a **simplified, practical approach** suitable for demonstration and learning.

### What This Project Does

This system analyzes network traffic and:

- **Classifies** traffic into Normal or Known Attack types (Backdoor, Injection, Password, DDoS, Ransomware)
- **Detects** unknown/suspicious attacks using simplified open-set detection
- **Makes three-way decisions:**
  - **LABEL:** Recognized traffic with high confidence
  - **ABSTAIN:** Accepted but low confidence
  - **REJECT:** Unfamiliar or out-of-distribution traffic
- **Provides** a web dashboard for CSV upload and results visualization

### Key Features

✅ **LightGBM Classifier** for known attack detection

---

## 🚀 Quick Start

### Option 1: Automated Setup (Recommended)
```powershell
# Run the quick start script
.\quick_start.ps1
```

### Option 2: Manual Setup
See **[HOW_TO_RUN.md](HOW_TO_RUN.md)** for complete step-by-step instructions.

### Quick Commands
```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Start backend (Terminal 1)
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# 3. Start frontend (Terminal 2)
cd frontend
npm run dev
```

**Access the application:**
- 🎨 **Frontend Dashboard**: http://localhost:5173
- 🔧 **Backend API**: http://localhost:8000
- 📚 **API Documentation**: http://localhost:8000/docs

---

## 📋 More Features  
✅ **Simplified OOD Detection** using 3 signals (MSP, Mahalanobis, KNN)  
✅ **Three-Way Decision Engine** (LABEL/ABSTAIN/REJECT)  
✅ **FastAPI Backend** with REST API  
✅ **React Dashboard** with Tailwind CSS  
✅ **SQLite Database** for prediction history  
✅ **CSV Upload & Batch Prediction**  
✅ **Results Visualization**  

### This is a Simplified Prototype

⚠️ **Important:** This is NOT a full research reproduction. It's a medium-level working prototype that:
- Uses **1 ML model** (LightGBM) instead of ensemble
- Implements **3 OOD signals** instead of 7
- Has **no device-specific modeling**
- Has **no temperature scaling calibration**
- Works with **TON_IoT dataset only**
- Runs **locally on CPU** (no GPU required)

**All simplifications are documented.** See [PROJECT_PLAN.md](PROJECT_PLAN.md) for details.

---

## 🏗️ Simplified Architecture

```
CSV Upload → Preprocessing → LightGBM Classifier → Class Probabilities
                                                  ↓
                                        OOD Detection (3 signals)
                                                  ↓
                                        Three-Way Decision
                                                  ↓
                                     LABEL / ABSTAIN / REJECT
                                                  ↓
                                        Dashboard Display
```

---

## 📊 Current Status

**Project Phase:** 2 of 12 (Dataset Analysis In Progress)  
**Completion:** ~15%  
**Last Updated:** December 11, 2026

### ✅ Completed
- Phase 1: Project Setup & Environment Configuration

### 🔄 In Progress
- Phase 2: Dataset Analysis

### 📋 Upcoming
- Phase 3-6: ML Pipeline (Preprocessing, Training, OOD, Decision Engine)
- Phase 7-10: Backend & Frontend Development
- Phase 11-12: Testing & Documentation

---

## 🚀 Quick Start

### System Requirements
- **OS:** Windows 11 (or Windows 10, Linux, macOS)
- **RAM:** 8 GB minimum, 16 GB recommended
- **Storage:** 20 GB free space
- **CPU:** 4+ cores recommended
- **GPU:** Not required (CPU-only)

### Installation (Already Complete ✅)

The virtual environment and dependencies are already set up from Phase 1.

To activate the environment:

```powershell
cd "g:\Final-year Projects\Trustworthy Open-Set IoT"
.\.venv\Scripts\Activate.ps1
```

Verify installation:

```powershell
python scripts/verify_environment.py
```

---

## 📁 Simplified Project Structure

```
DA-DCC-IDS/
│
├── backend/                    # FastAPI Backend
│   ├── app/                   # Application code
│   │   ├── main.py           # FastAPI entry point
│   │   ├── config.py         # Configuration
│   │   ├── database.py       # SQLite connection
│   │   ├── models.py         # Database models
│   │   ├── schemas.py        # Pydantic schemas
│   │   └── routes/           # API endpoints
│   │
│   ├── ml/                    # ML Logic
│   │   ├── model.py          # LightGBM classifier
│   │   ├── ood_detector.py   # OOD detection (3 signals)
│   │   ├── decision_engine.py # Three-way decision
│   │   ├── preprocessor.py   # Preprocessing
│   │   └── evaluator.py      # Evaluation
│   │
│   ├── models/               # Saved models
│   ├── data/uploads/         # Uploaded CSVs
│   └── requirements.txt      # Backend dependencies
│
├── frontend/                  # React Dashboard
│   ├── src/
│   │   ├── components/       # React components
│   │   ├── pages/            # Dashboard pages
│   │   ├── services/         # API services
│   │   └── App.tsx           # Main app
│   │
│   └── package.json
│
├── dataset/                   # Datasets
│   ├── raw/                  # Original CSVs
│   └── processed/            # Processed data
│
├── notebooks/                 # Jupyter notebooks
│   ├── 01_dataset_exploration.ipynb
│   ├── 02_preprocessing.ipynb
│   ├── 03_model_training.ipynb
│   └── 04_evaluation.ipynb
│
├── reports/                   # Generated reports
│   ├── eda/                  # EDA plots
│   └── evaluation/           # Metrics
│
├── .venv/                     # Virtual environment
├── database.db               # SQLite database
├── requirements.txt          # Main dependencies
├── PROJECT_PLAN.md           # Simplified plan
└── README.md                 # This file
```

---

## 🛠️ Technology Stack

### Machine Learning
- **Core:** NumPy, Pandas, scikit-learn
- **Classifier:** LightGBM (single model)
- **Visualization:** Matplotlib, Seaborn

### Backend
- **Framework:** FastAPI
- **Server:** Uvicorn
- **Database:** SQLite + SQLAlchemy
- **Validation:** Pydantic

### Frontend
- **Framework:** React + TypeScript
- **Build Tool:** Vite
- **Styling:** Tailwind CSS
- **Charts:** Recharts
- **HTTP Client:** Axios
- **Icons:** Lucide React

---

## 📚 Documentation

- **[PROJECT_PLAN.md](PROJECT_PLAN.md)** - Simplified project plan and methodology
- **[INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md)** - Setup instructions (Phase 1)
- **[RESEARCH_ANALYSIS.md](docs/RESEARCH_ANALYSIS.md)** - Research background
- **[PROJECT_PROGRESS.md](PROJECT_PROGRESS.md)** - Original detailed tracking

---

## 🔬 Simplified Methodology

### Dataset
**TON_IoT Network Traffic Dataset**
- **6 Known Classes:** Normal, Backdoor, Injection, Password, DDoS, Ransomware
- **2 Unknown Classes** (for testing): XSS, Scanning

### Classification
- **Model:** LightGBM (single classifier, no ensemble)
- **Features:** Use available TON_IoT features
- **Target:** >85% accuracy on known classes

### Open-Set Detection (Simplified)
**3 OOD Signals:**
1. **Maximum Softmax Probability (MSP)** - Classification confidence
2. **Mahalanobis Distance** - Distance from training distribution
3. **K-Nearest Neighbor Distance** - Distance to k=50 nearest samples

**Combined OOD Score:** Normalized weighted average of 3 signals

### Three-Way Decision
```
if OOD_score < ood_threshold:
    return REJECT  # Unknown/suspicious
elif confidence < conf_threshold:
    return ABSTAIN  # Low confidence
else:
    return LABEL  # Predict class
```

---

## 🎯 Target Performance

### Classification (Known Classes)
- Accuracy: >85%
- Macro F1-Score: >0.80

### Open-Set Detection
- Known vs Unknown separation: Clear distinction
- Reasonable false positive rate

### Three-Way Decision
- Coverage: >70% of samples labeled
- Reasonable abstention rate: 10-30%

---

## 🔧 Development Phases (12 Simplified)

1. ✅ **Project Setup** - Environment configured
2. 🔄 **Dataset Analysis** - IN PROGRESS
3. 📋 **Data Preprocessing** - Next
4. 📋 **ML Model Training** - LightGBM classifier
5. 📋 **OOD Detection** - 3 signals implementation
6. 📋 **Decision Engine** - Three-way logic
7. 📋 **FastAPI Backend** - REST API
8. 📋 **SQLite Database** - Prediction history
9. 📋 **React Dashboard** - UI development
10. 📋 **Frontend Integration** - Connect to API
11. 📋 **Testing & Fixes** - End-to-end testing
12. 📋 **Documentation** - Final deliverable

---

## ⚠️ Known Limitations

This is a **simplified prototype**, not a full research implementation:

1. **Single Model:** LightGBM only (no ensemble)
2. **3 OOD Signals:** Instead of 7 from research
3. **No Device-Specific Modeling:** Global model for all devices
4. **No Temperature Scaling:** Direct threshold calibration
5. **Single Dataset:** TON_IoT only
6. **CSV Upload Only:** No real-time network monitoring
7. **Local SQLite:** Not production-ready database
8. **CPU-Only:** No GPU optimization

**All limitations documented in final delivery.**

---

## 🧪 Testing

Environment verification (already done):

```powershell
python scripts/verify_environment.py
```

Hardware inspection:

```powershell
python scripts/inspect_hardware.py
```

(More tests will be added in Phase 11)

---

## 📈 Development Workflow

**Phase-by-Phase Approach:**
- Complete one phase at a time
- Test after each phase
- Get approval before proceeding
- Document as we go

**Current Focus:** Phase 2 - Dataset Analysis

---

## 🤝 Project Type

**Academic Project:** Final-Year Engineering Demonstration  
**Goal:** Working prototype with practical ML implementation  
**Approach:** Simplified, understandable, functional  
**Timeline:** 12 phases over ~40-60 days

---

## 📝 License

This project is part of a final-year engineering project.

---

## 🙏 Acknowledgments

- Inspired by research on open-set IoT intrusion detection
- TON_IoT dataset from UNSW Canberra
- Built with open-source tools

---

**Status:** 🔧 In Development | Phase 2 of 12  
**Type:** Medium-Level Working Prototype  
**Last Updated:** December 11, 2026

For detailed plans, see [PROJECT_PLAN.md](PROJECT_PLAN.md)
