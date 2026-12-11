"""
Application configuration for the DA-DCC-IDS backend.
"""

import os
from pathlib import Path

# Project root (two levels up from backend/app/config.py)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Data / model paths
RAW_CSV = BASE_DIR / "train_test_network.csv"
UPLOAD_DIR = BASE_DIR / "backend" / "data" / "uploads"
MODEL_DIR = BASE_DIR / "backend" / "models"
DB_PATH = BASE_DIR / "database.db"

# Ensure runtime directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

# API settings
API_TITLE = "DA-DCC-IDS API"
API_VERSION = "0.1.0"

# Batch prediction limits
MAX_UPLOAD_MB = 100
MAX_BATCH_ROWS_RETURNED = 1000  # rows included in the API response
