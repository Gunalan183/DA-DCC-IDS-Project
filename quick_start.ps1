# Quick Start Script for DA-DCC-IDS
# Run this script to set up and start the entire project

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "DA-DCC-IDS Quick Start" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment exists
if (!(Test-Path ".venv")) {
    Write-Host "[1/8] Creating virtual environment..." -ForegroundColor Yellow
    python -m venv .venv
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "[1/8] Virtual environment already exists" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "[2/8] Activating virtual environment..." -ForegroundColor Yellow
& ".\.venv\Scripts\Activate.ps1"
Write-Host "✓ Virtual environment activated" -ForegroundColor Green

# Check if dependencies are installed
Write-Host "[3/8] Checking dependencies..." -ForegroundColor Yellow
$needsInstall = $false
try {
    python -c "import lightgbm, fastapi, pandas" 2>$null
    if ($LASTEXITCODE -ne 0) { $needsInstall = $true }
} catch {
    $needsInstall = $true
}

if ($needsInstall) {
    Write-Host "Installing Python dependencies (this may take 5-10 minutes)..." -ForegroundColor Yellow
    pip install -r requirements.txt --quiet
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "✓ Dependencies already installed" -ForegroundColor Green
}

# Check if dataset exists
Write-Host "[4/8] Checking dataset..." -ForegroundColor Yellow
if (!(Test-Path "train_test_network.csv")) {
    Write-Host "⚠ Dataset not found: train_test_network.csv" -ForegroundColor Red
    Write-Host "Please place the dataset file in the project root directory." -ForegroundColor Red
    Write-Host "Press Enter to continue anyway (will skip training)..."
    Read-Host
    $skipTraining = $true
} else {
    Write-Host "✓ Dataset found" -ForegroundColor Green
    $skipTraining = $false
}

# Check if models are trained
Write-Host "[5/8] Checking trained models..." -ForegroundColor Yellow
$modelsExist = (Test-Path "backend\models\lgbm_classifier.pkl") -and `
               (Test-Path "backend\models\preprocessor.pkl") -and `
               (Test-Path "backend\models\ood_params.pkl")

if (!$modelsExist -and !$skipTraining) {
    Write-Host "Models not found. Training now (this will take 10-20 minutes)..." -ForegroundColor Yellow
    
    # Preprocess data
    Write-Host "  → Preprocessing data..." -ForegroundColor Cyan
    python scripts\run_preprocessing.py
    
    # Train classifier
    Write-Host "  → Training classifier..." -ForegroundColor Cyan
    python scripts\run_training.py
    
    # Train OOD detector
    Write-Host "  → Training OOD detector..." -ForegroundColor Cyan
    python scripts\run_ood.py
    
    Write-Host "✓ Models trained successfully" -ForegroundColor Green
} elseif ($modelsExist) {
    Write-Host "✓ Models already trained" -ForegroundColor Green
} else {
    Write-Host "⚠ Skipping training (no dataset)" -ForegroundColor Yellow
}

# Check frontend dependencies
Write-Host "[6/8] Checking frontend dependencies..." -ForegroundColor Yellow
if (!(Test-Path "frontend\node_modules")) {
    Write-Host "Installing frontend dependencies (this may take 3-5 minutes)..." -ForegroundColor Yellow
    Push-Location frontend
    npm install --silent
    Pop-Location
    Write-Host "✓ Frontend dependencies installed" -ForegroundColor Green
} else {
    Write-Host "✓ Frontend dependencies already installed" -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Prompt to start servers
Write-Host "Ready to start the application!" -ForegroundColor Cyan
Write-Host ""
Write-Host "You need to open TWO terminal windows:" -ForegroundColor Yellow
Write-Host ""
Write-Host "Terminal 1 - Backend Server:" -ForegroundColor Yellow
Write-Host "  cd backend" -ForegroundColor White
Write-Host "  ..\.venv\Scripts\Activate.ps1" -ForegroundColor White
Write-Host "  uvicorn app.main:app --reload --host 127.0.0.1 --port 8000" -ForegroundColor White
Write-Host ""
Write-Host "Terminal 2 - Frontend Dashboard:" -ForegroundColor Yellow
Write-Host "  cd frontend" -ForegroundColor White
Write-Host "  npm run dev" -ForegroundColor White
Write-Host ""
Write-Host "Then open your browser:" -ForegroundColor Cyan
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor White
Write-Host "  Backend API: http://localhost:8000" -ForegroundColor White
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor White
Write-Host ""

$response = Read-Host "Would you like to start the backend server now? (y/n)"
if ($response -eq "y" -or $response -eq "Y") {
    Write-Host ""
    Write-Host "Starting backend server..." -ForegroundColor Green
    Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
    Write-Host ""
    Set-Location backend
    & "..\.venv\Scripts\Activate.ps1"
    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
} else {
    Write-Host ""
    Write-Host "To start manually, run the commands above." -ForegroundColor Cyan
    Write-Host "See HOW_TO_RUN.md for complete instructions." -ForegroundColor Cyan
}
