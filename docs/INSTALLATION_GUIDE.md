# Installation Guide
# DA-DCC-IDS - Trustworthy Open-Set IoT Intrusion Detection System

**Version:** 1.0  
**Last Updated:** December 11, 2026

---

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Prerequisites](#prerequisites)
3. [Installation Steps](#installation-steps)
4. [Verification](#verification)
5. [Troubleshooting](#troubleshooting)
6. [Next Steps](#next-steps)

---

## System Requirements

### Minimum Requirements
- **OS:** Windows 10/11 (64-bit), Linux, or macOS
- **RAM:** 8 GB (16 GB recommended)
- **Storage:** 20 GB free space (more for datasets)
- **CPU:** Multi-core processor (4+ cores recommended)
- **Python:** 3.12 or higher

### Tested Configuration
- **OS:** Windows 11 Pro Build 26200
- **CPU:** Intel Core i7-8650U @ 1.90GHz (4 cores, 8 threads)
- **RAM:** 16 GB
- **Storage:** 112 GB free
- **GPU:** Intel UHD Graphics 620 (integrated - CPU-only mode)
- **Python:** 3.14.2

### GPU Support
- **Optional:** NVIDIA GPU with CUDA support
- **Default:** CPU-only implementations work out of the box
- If you have an NVIDIA GPU, you can install GPU versions of libraries for faster training

---

## Prerequisites

### 1. Python Installation

Ensure Python 3.12 or higher is installed:

```powershell
python --version
```

**Expected output:** `Python 3.12.x` or higher

If Python is not installed, download from [python.org](https://www.python.org/downloads/).

### 2. Git (Optional)

For version control:

```powershell
git --version
```

Download from [git-scm.com](https://git-scm.com/) if needed.

### 3. Node.js and npm (For Frontend - Phase 14)

Will be needed later for the React dashboard:

```powershell
node --version
npm --version
```

Download from [nodejs.org](https://nodejs.org/) if needed.

---

## Installation Steps

### Step 1: Clone or Download the Project

Navigate to your projects directory:

```powershell
cd "g:\Final-year Projects\Trustworthy Open-Set IoT"
```

Or clone from repository:

```powershell
git clone <repository-url>
cd DA-DCC-IDS
```

### Step 2: Create Virtual Environment

Create a Python virtual environment:

```powershell
python -m venv .venv
```

### Step 3: Activate Virtual Environment

**On Windows:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**On Linux/macOS:**

```bash
source .venv/bin/activate
```

You should see `(.venv)` prefix in your terminal.

### Step 4: Upgrade pip

```powershell
python -m pip install --upgrade pip setuptools wheel
```

### Step 5: Install Dependencies

Install all required packages:

```powershell
pip install -r requirements.txt
```

**This will install:**
- Core scientific computing: NumPy, Pandas, SciPy
- Machine learning: scikit-learn, LightGBM, XGBoost, CatBoost
- Visualization: Matplotlib, Seaborn, Plotly
- Backend: FastAPI, Uvicorn, Pydantic
- Jupyter notebooks
- Testing and code quality tools

**Installation time:** 5-10 minutes depending on internet speed

### Step 6: Generate Locked Requirements

Generate a locked requirements file for reproducibility:

```powershell
pip freeze > requirements-lock.txt
```

---

## Verification

### Hardware Inspection

Run the hardware inspection script to see your system capabilities:

```powershell
python scripts/inspect_hardware.py
```

**Expected output:**
- System information (OS, Python version)
- CPU details (cores, frequency)
- Memory status
- Disk space
- GPU detection (if available)
- ML workload recommendations

### Environment Verification

Verify all packages are installed correctly:

```powershell
python scripts/verify_environment.py
```

**Expected output:**
- ✓ All 29 packages imported successfully
- ✓ All 7 operation tests passed
- ✓ ENVIRONMENT VERIFICATION SUCCESSFUL

If all checks pass, your environment is ready! 🎉

---

## Troubleshooting

### Issue 1: PowerShell Execution Policy Error

**Error:**
```
.\.venv\Scripts\Activate.ps1 : File cannot be loaded because running scripts is disabled...
```

**Solution:**

Run PowerShell as Administrator and execute:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then try activating the virtual environment again.

### Issue 2: Package Installation Fails

**Error:** `ERROR: Could not build wheels for <package>`

**Solution 1:** Ensure you're using Python 3.12 or higher with 64-bit version

```powershell
python -c "import struct; print(struct.calcsize('P') * 8)"
```

Should output: `64`

**Solution 2:** Install Visual C++ Redistributable if on Windows

Download from: [Microsoft Visual C++ Downloads](https://aka.ms/vs/17/release/vc_redist.x64.exe)

**Solution 3:** Try installing packages individually

```powershell
pip install numpy pandas scipy
pip install scikit-learn
pip install lightgbm xgboost catboost
```

### Issue 3: Import Error After Installation

**Error:** `ModuleNotFoundError: No module named '<package>'`

**Solution:**

Ensure virtual environment is activated (you should see `(.venv)` prefix).

If not activated:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Issue 4: Memory Error During Installation

**Error:** `MemoryError` during package installation

**Solution:**

Install packages one at a time and restart terminal between installations:

```powershell
pip install --no-cache-dir numpy
pip install --no-cache-dir pandas
# ... continue with other packages
```

### Issue 5: Slow Installation

**Cause:** Large packages being compiled from source

**Solution:**

Use pre-built binary wheels (should happen automatically on Windows):

```powershell
pip install --only-binary :all: numpy pandas scipy scikit-learn
```

---

## Package Versions

### Core Scientific Computing
- **NumPy:** 2.5.5
- **Pandas:** 3.1.2
- **SciPy:** 1.18.1

### Machine Learning
- **scikit-learn:** 1.10.0
- **LightGBM:** 4.7.0
- **XGBoost:** 3.4.1
- **CatBoost:** 1.2.10

### Visualization
- **Matplotlib:** 3.11.2
- **Seaborn:** 0.13.2
- **Plotly:** 7.2.0

### Backend
- **FastAPI:** 0.167.0
- **Uvicorn:** 0.56.0
- **Pydantic:** 2.14.4

### Testing
- **pytest:** 9.2.0
- **pytest-cov:** (included)
- **pytest-asyncio:** 1.5.0

### Code Quality
- **Black:** 26.12.0
- **Flake8:** 7.5.0
- **mypy:** (included)

---

## Recommended Hardware Configuration

Based on hardware inspection results, the recommended configuration for ML training:

### CPU Worker Threads
- **Recommended:** 3 worker threads (for 4-core CPU)
- Leave 1 core for OS and other processes

**Usage:**
```python
# In scikit-learn
model.fit(X, y, n_jobs=3)

# In LightGBM
params = {'num_threads': 3}

# In XGBoost
model = xgboost.XGBClassifier(n_jobs=3)
```

### Memory Management
- Use Parquet format for processed datasets (more efficient than CSV)
- Implement chunked data loading for large files
- Monitor memory usage with `psutil`

### Storage
- Keep raw datasets in `data/raw/`
- Store processed data in `data/processed/` as Parquet
- Save models in `models/` directory

---

## Deactivating Virtual Environment

When you're done working, deactivate the virtual environment:

```powershell
deactivate
```

---

## Updating Dependencies

To update all packages to their latest compatible versions:

```powershell
pip install --upgrade -r requirements.txt
pip freeze > requirements-lock.txt
```

**⚠️ Warning:** This may cause compatibility issues. Test thoroughly after updating.

---

## Uninstallation

To completely remove the project:

1. Deactivate virtual environment:
   ```powershell
   deactivate
   ```

2. Delete the project directory:
   ```powershell
   Remove-Item -Recurse -Force "g:\Final-year Projects\Trustworthy Open-Set IoT"
   ```

---

## Next Steps

After successful installation:

1. ✅ **Phase 1 Complete:** Development environment is ready
2. ⏭️ **Phase 2:** Dataset Acquisition & Exploratory Data Analysis
   - Load `train_test_network.csv`
   - Perform EDA
   - Understand dataset structure

**Proceed to Phase 2:**
```powershell
# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Start Jupyter notebook for EDA
jupyter notebook notebooks/01_dataset_analysis.ipynb
```

---

## Support and Resources

### Documentation
- `docs/RESEARCH_ANALYSIS.md` - Research methodology and approach
- `PROJECT_PROGRESS.md` - Track project phases
- `README.md` - Project overview

### Scripts
- `scripts/inspect_hardware.py` - Hardware inspection
- `scripts/verify_environment.py` - Environment verification

### Getting Help
- Review troubleshooting section above
- Check error messages carefully
- Verify Python version and architecture (64-bit)
- Ensure virtual environment is activated

---

**Installation Status:** ✅ Complete  
**Environment Verified:** ✅ All checks passed  
**Ready for Phase 2:** ✅ Yes

**Last Verified:** December 11, 2026
