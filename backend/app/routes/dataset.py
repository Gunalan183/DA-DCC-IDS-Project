"""Dataset upload and info endpoints."""

import time
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app import database
from backend.app.config import MAX_UPLOAD_MB, UPLOAD_DIR
from backend.app.schemas import DatasetInfo, DatasetUploadResponse

router = APIRouter()


@router.post("/upload", response_model=DatasetUploadResponse)
async def upload_dataset(file: UploadFile = File(...)) -> DatasetUploadResponse:
    """Upload a TON_IoT-format CSV file for later batch prediction."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted")

    # Size guard
    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f} MB). Max is {MAX_UPLOAD_MB} MB.",
        )

    # Save to uploads dir
    safe_name = Path(file.filename).name
    stamp = int(time.time())
    saved_path = UPLOAD_DIR / f"{stamp}_{safe_name}"
    saved_path.write_bytes(contents)

    # Validate it parses as a dataframe with expected columns
    try:
        df = pd.read_csv(saved_path, nrows=5)
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")

    if "type" not in df.columns and "label" not in df.columns:
        # Not fatal - prediction doesn't need labels - but warn via message
        pass

    # Count rows cheaply (full read for accurate count)
    n_rows = sum(1 for _ in open(saved_path, "rb")) - 1
    n_cols = len(df.columns)

    dataset_id = database.insert_dataset(safe_name, n_rows, n_cols)

    return DatasetUploadResponse(
        dataset_id=dataset_id,
        filename=safe_name,
        n_rows=n_rows,
        n_columns=n_cols,
        message=f"Uploaded {safe_name}: {n_rows:,} rows, {n_cols} columns",
    )


@router.get("/info")
def dataset_info() -> dict:
    """Return uploaded dataset history (most recent first)."""
    datasets = database.list_datasets(limit=20)
    return {"datasets": [DatasetInfo(**d).model_dump() for d in datasets]}
