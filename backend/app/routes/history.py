"""Prediction history endpoints."""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from backend.app import database
from backend.app.schemas import HistoryResponse, PredictionRecord

router = APIRouter()


@router.get("", response_model=HistoryResponse)
def list_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    decision: Optional[str] = Query(None, description="LABEL | ABSTAIN | REJECT"),
    attack_name: Optional[str] = None,
    date_from: Optional[str] = Query(None, description="ISO date, e.g. 2026-12-01"),
    date_to: Optional[str] = Query(None, description="ISO date, e.g. 2026-12-31"),
) -> HistoryResponse:
    result = database.list_predictions(
        page=page,
        page_size=page_size,
        decision=decision,
        attack_name=attack_name,
        date_from=date_from,
        date_to=date_to,
    )
    return HistoryResponse(
        total=result["total"],
        page=result["page"],
        page_size=result["page_size"],
        pages=result["pages"],
        items=[PredictionRecord(**r) for r in result["items"]],
    )


@router.get("/{pred_id}", response_model=PredictionRecord)
def get_history_item(pred_id: int) -> PredictionRecord:
    record = database.get_prediction(pred_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return PredictionRecord(**record)
