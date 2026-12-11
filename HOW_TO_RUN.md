# 🚀 How to Run DA-DCC-IDS Project

Complete guide to run the DA-DCC-IDS (Device-Aware Domain-Confident Classifier for IoT Intrusion Detection System) from scratch.

---

## 📋 Prerequisites

### System Requirements
- **OS**: Windows 11 (or Windows 10)
- **RAM**: 8GB minimum, 16GB recommended
- **Disk Space**: 2GB free space
- **CPU**: Multi-core processor (Intel i5/i7 or AMD equivalent)

### Software Requirements
- **Python**: 3.10 or higher (you have 3.14.2 ✅)
- **Node.js**: 18.x or higher (you have v26.3.1 ✅)
- **Git**: For version control

---

## 🏗️ Project Structure

```
DA-DCC-IDS/
├── backend/              # FastAPI backend
│   ├── ml/              # ML models & logic
│   ├── app/             # API routes
│   └── models/          # Trained model files
├── frontend/            # React dashboard
├── dataset/             # Data storage
├── scripts/             # Training scripts
├── reports/             # Evaluation reports
└── train_test_network.csv  # Main dataset
```

---

## 🔧 Step-by-Step Setup

### Step 1: Clone the Repository

```powershell
cd "g:\Final-year Projects"
git clone https://github.com/Gunalan183/DA-DCC-IDS-Project.git
cd "DA-DCC-IDS-Project"
```

---

### Step 2: Setup Python Virtual Environment

```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Upgrade pip
python -m pip install --upgrade pip

# Install Python dependencies
pip install -r requirements.txt
```

**Expected time:** 5-10 minutes

---

### Step 3: Verify Environment

```powershell
# Check Python version
python --version
# Should show: Python 3.14.2 or similar

# Verify key packages
python -c "import lightgbm; print('LightGBM:', lightgbm.__version__)"
python -c "import fastapi; print('FastAPI:', fastapi.__version__)"
python -c "import pandas; print('Pandas:', pandas.__version__)"
```

---

### Step 4: Prepare Dataset

**Option A: If you have the dataset file**
```powershell
# Place train_test_network.csv in project root
# File should be: train_test_network.csv (211,043 rows × 44 columns)
```

**Option B: Download dataset**
```powershell
# Download from your source (Kaggle, university server, etc.)
# Save as: train_test_network.csv in project root
```

**Verify dataset:**
```powershell
python -c "import pandas as pd; df = pd.read_csv('train_test_network.csv'); print(f'Dataset: {df.shape[0]} rows × {df.shape[1]} columns')"
```

---

### Step 5: Run Exploratory Data Analysis (Optional)

```powershell
# Activate virtual environment if not already active
.\.venv\Scripts\Activate.ps1

# Run EDA script
python scripts/run_eda.py
```

**Output:**
- `reports/eda/attack_type_distribution.png`
- `reports/eda/correlation_heatmap.png`
- `reports/eda/dataset_summary.json`
- `reports/eda/known_vs_unknown.png`

**Time:** 2-3 minutes

---

### Step 6: Preprocess Data

```powershell
python scripts/run_preprocessing.py
```

**Output:**
- `dataset/processed/train.parquet`
- `dataset/processed/test.parquet`
- `dataset/processed/known_test.parquet`
- `dataset/processed/unknown_test.parquet`

**Time:** 3-5 minutes

---

### Step 7: Train Models

```powershell
# Train LightGBM classifier
python scripts/run_training.py
```

**Output (backend/models/):**
- `lgbm_classifier.pkl` - Trained LightGBM model
- `preprocessor.pkl` - Fitted preprocessor
- `feature_names.json` - Feature list
- `class_names.json` - Attack type labels
- `feature_importances.csv` - Feature importance scores

**Time:** 5-10 minutes

---

### Step 8: Train OOD Detector

```powershell
# Train Out-of-Distribution detector
python scripts/run_ood.py
```

**Output (backend/models/):**
- `ood_params.pkl` - OOD detection parameters
- `ood_reference.npy` - Reference embeddings
- `ood_config.json` - OOD configuration

**Time:** 3-5 minutes

---

### Step 9: Evaluate Decision Engine

```powershell
# Test three-way decision engine
python scripts/run_decision.py
```

**Output (reports/evaluation/):**
- `confusion_matrix.png`
- `decision_distribution.png`
- `ood_score_distribution.png`
- `metrics.json`
- `ood_metrics.json`
- `decision_metrics.json`

**Time:** 2-3 minutes

---

## 🚀 Running the Application

### Terminal 1: Start Backend Server

```powershell
# Navigate to backend folder
cd backend

# Activate virtual environment
..\.venv\Scripts\Activate.ps1

# Start FastAPI server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

**Backend will be available at:** http://localhost:8000

**API Documentation:** http://localhost:8000/docs (Swagger UI)

---

### Terminal 2: Start Frontend Dashboard

**Open a NEW terminal window:**

```powershell
# Navigate to frontend folder
cd "g:\Final-year Projects\Trustworthy Open-Set IoT\frontend"

# Install dependencies (first time only)
npm install

# Start development server
npm run dev
```

**Expected output:**
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

**Frontend will be available at:** http://localhost:5173

---

## 🎯 Using the Application

### 1. Open Dashboard
- Navigate to: http://localhost:5173
- You should see the DA-DCC-IDS dashboard

### 2. Upload Dataset
- Click **"Upload CSV"** in the sidebar
- Upload a CSV file with network traffic data
- File must have 44 features matching training data

### 3. Run Predictions
- System analyzes each sample
- Applies three-way decision:
  - **REJECT**: Unknown attack (OOD detected)
  - **ABSTAIN**: Low confidence (uncertain)
  - **LABEL**: Known attack (confident classification)

### 4. View Results
- **Results Page**: See prediction details per sample
- **History Page**: View past predictions
- **Model Evaluation**: Check model metrics
- **Dashboard**: Overview statistics

---

## 🧪 Testing the System

### Quick Test with Sample Data

```powershell
# Activate environment
.\.venv\Scripts\Activate.ps1

# Run end-to-end test
python -m pytest tests/end_to_end/test_pipeline_e2e.py -v
```

### Unit Tests

```powershell
# Test preprocessor
python -m pytest tests/unit/test_preprocessor.py -v

# Test decision engine
python -m pytest tests/unit/test_decision_engine.py -v

# Test database
python -m pytest tests/unit/test_database.py -v
```

### API Tests

```powershell
# Test API endpoints
python -m pytest tests/integration/test_api.py -v
```

---

## 🔍 API Endpoints

### Health Check
```bash
curl http://localhost:8000/health
```

### Single Prediction
```bash
curl -X POST http://localhost:8000/api/v1/prediction/predict \
  -H "Content-Type: application/json" \
  -d @sample_data.json
```

### Batch Prediction
```bash
curl -X POST http://localhost:8000/api/v1/prediction/batch \
  -F "file=@test_samples.csv"
```

### Model Info
```bash
curl http://localhost:8000/api/v1/model/info
```

### Dashboard Stats
```bash
curl http://localhost:8000/api/v1/dashboard/stats
```

---

## 📊 Expected Performance

### Model Metrics
- **Accuracy**: ~90-94% (on known classes)
- **OOD Detection AUROC**: ~85-90%
- **Inference Speed**: <100ms per sample

### Decision Distribution (Typical)
- **LABEL**: 70-75% (confident predictions)
- **ABSTAIN**: 10-15% (uncertain cases)
- **REJECT**: 10-15% (unknown attacks)

---

## 🛠️ Troubleshooting

### Issue: Backend won't start

**Error:** `ModuleNotFoundError: No module named 'lightgbm'`

**Solution:**
```powershell
cd backend
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

### Issue: Models not found

**Error:** `FileNotFoundError: backend/models/lgbm_classifier.pkl`

**Solution:**
```powershell
# Train models first
python scripts/run_training.py
python scripts/run_ood.py
```

---

### Issue: Frontend won't start

**Error:** `Cannot find module 'react'`

**Solution:**
```powershell
cd frontend
npm install
npm run dev
```

---

### Issue: Dataset not found

**Error:** `FileNotFoundError: train_test_network.csv`

**Solution:**
```powershell
# Ensure dataset is in project root
# Check with:
Get-ChildItem train_test_network.csv
```

---

### Issue: Port already in use

**Error:** `Address already in use: 8000`

**Solution:**
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill process (replace PID with actual process ID)
taskkill /PID <PID> /F

# Or use different port
uvicorn app.main:app --reload --port 8001
```

---

## 🎓 Project Components Explained

### 1. **LightGBM Classifier**
- Single model (300 trees)
- Classifies 7 known attack types
- Located: `backend/ml/model.py`

### 2. **OOD Detector**
- 3 signals: MSP, Mahalanobis, KNN
- Detects unknown/novel attacks
- Located: `backend/ml/ood_detector.py`

### 3. **Decision Engine**
- Three-way decision: REJECT/ABSTAIN/LABEL
- Confidence thresholding
- Located: `backend/ml/decision_engine.py`

### 4. **FastAPI Backend**
- REST API endpoints
- SQLite database
- Located: `backend/app/`

### 5. **React Frontend**
- Dashboard and visualization
- File upload and results display
- Located: `frontend/src/`

---

## 📚 Additional Commands

### View Dataset Statistics
```powershell
python -c "import pandas as pd; df = pd.read_csv('train_test_network.csv'); print(df.describe())"
```

### Check Model Performance
```powershell
python -c "import json; print(json.load(open('reports/evaluation/metrics.json', 'r')))"
```

### View Feature Importance
```powershell
python -c "import pandas as pd; print(pd.read_csv('backend/models/feature_importances.csv').head(10))"
```

### Database Query
```powershell
sqlite3 database.db "SELECT COUNT(*) FROM predictions;"
```

---

## 🎯 Demo Checklist

Before presenting your project:

- [ ] Backend server running (http://localhost:8000)
- [ ] Frontend dashboard running (http://localhost:5173)
- [ ] All models trained and loaded
- [ ] Sample dataset ready for upload
- [ ] Screenshots of results prepared
- [ ] Evaluation metrics available (reports/evaluation/)
- [ ] API documentation accessible (/docs)

---

## 📞 Support

If you encounter issues:

1. Check error messages in terminal
2. Verify all dependencies installed
3. Ensure dataset is properly formatted
4. Check GitHub issues: https://github.com/Gunalan183/DA-DCC-IDS-Project/issues

---

## 📄 License

This is a final-year engineering project prototype for educational purposes.

---

**Last Updated:** December 11, 2026  
**Project:** DA-DCC-IDS (Trustworthy Open-Set IoT Intrusion Detection)  
**Author:** Gunalan183
