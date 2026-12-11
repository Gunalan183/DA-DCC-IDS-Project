"""Prediction endpoints: single record and batch CSV."""

import time
from pathlib import Path
from typing import List

import pandas as pd
from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app import database, state
from backend.app.config import MAX_BATCH_ROWS_RETURNED, MAX_UPLOAD_MB, UPLOAD_DIR
from backend.app.schemas import (
    BatchPredictResponse,
    PredictRequest,
    PredictionResult,
)

router = APIRouter()


def _coerce_numeric(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce known numeric feature columns to numeric dtype (JSON inputs
    may arrive as strings)."""
    pp = state.get_preprocessor()
    for col in pp.numeric_features:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def _result_row(row: pd.Series, prediction_id: int | None = None) -> PredictionResult:
    return PredictionResult(
        attack_class=int(row["attack_class"]),
        attack_name=row["attack_name"],
        confidence=float(row["confidence"]),
        ood_score=float(row["ood_score"]),
        decision=row["decision"],
        reason=row["reason"],
        prediction_id=prediction_id,
    )


@router.post("/predict", response_model=PredictionResult)
def predict_single(body: PredictRequest) -> PredictionResult:
    """Predict a single traffic record from a feature dictionary."""
    engine = state.get_engine()
    pp = state.get_preprocessor()

    df = pd.DataFrame([body.features])
    df = _coerce_numeric(df)

    try:
        X = pp.transform(df)
        result = engine.decide(X).iloc[0]
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Prediction failed: {exc}")

    pred_id = database.insert_prediction(
        {
            "src_ip": body.features.get("src_ip"),
            "dst_ip": body.features.get("dst_ip"),
            "proto": body.features.get("proto"),
            "attack_class": int(result["attack_class"]),
            "attack_name": result["attack_name"],
            "confidence": float(result["confidence"]),
            "ood_score": float(result["ood_score"]),
            "decision": result["decision"],
            "reason": result["reason"],
        }
    )

    return _result_row(result, prediction_id=pred_id)


@router.post("/predict/batch", response_model=BatchPredictResponse)
async def predict_batch(file: UploadFile = File(...)) -> BatchPredictResponse:
    """Run predictions on an uploaded TON_IoT-format CSV file."""
    engine = state.get_engine()
    pp = state.get_preprocessor()

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are accepted")

    contents = await file.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f} MB). Max is {MAX_UPLOAD_MB} MB.",
        )

    safe_name = Path(file.filename).name
    stamp = int(time.time())
    saved_path = UPLOAD_DIR / f"batch_{stamp}_{safe_name}"
    saved_path.write_bytes(contents)

    try:
        df = pd.read_csv(saved_path)
    except Exception as exc:
        saved_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}")

    if len(df) == 0:
        raise HTTPException(status_code=400, detail="CSV file is empty")

    # Register dataset
    dataset_id = database.insert_dataset(safe_name, len(df), len(df.columns))

    # Preprocess -> decide
    try:
        X = pp.transform(df)
        results = engine.decide(X)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Batch prediction failed: {exc}")

    # Build DB records (metadata columns aligned by position)
    meta_cols = [c for c in ("src_ip", "dst_ip", "proto") if c in df.columns]
    result_rows = results.to_dict(orient="records")
    meta_rows = (
        df[meta_cols].to_dict(orient="records") if meta_cols else [{}] * len(result_rows)
    )

    records: List[dict] = []
    for row, meta in zip(result_rows, meta_rows):
        rec = {
            "dataset_id": dataset_id,
            "attack_class": int(row["attack_class"]),
            "attack_name": row["attack_name"],
            "confidence": float(row["confidence"]),
            "ood_score": float(row["ood_score"]),
            "decision": row["decision"],
            "reason": row["reason"],
        }
        for col in meta_cols:
            rec[col] = meta[col]
        records.append(rec)

    database.insert_predictions(records)

    decision_counts = results["decision"].value_counts().to_dict()
    truncated = len(results) > MAX_BATCH_ROWS_RETURNED
    returned = results.head(MAX_BATCH_ROWS_RETURNED)

    return BatchPredictResponse(
        dataset_id=dataset_id,
        filename=safe_name,
        n_rows=len(df),
        decision_counts={k: int(v) for k, v in decision_counts.items()},
        results=[_result_row(r) for _, r in returned.iterrows()],
        truncated=truncated,
        message=(
            f"Processed {len(df):,} rows. "
            f"Returning first {len(returned):,} results"
            + (" (truncated)." if truncated else ".")
        ),
    )
