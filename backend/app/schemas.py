"""
Pydantic schemas for the DA-DCC-IDS API.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ----------------------------------------------------------------------
# Health
# ----------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: str
    version: str
    model_loaded: bool
    ood_loaded: bool


# ----------------------------------------------------------------------
# Dataset
# ----------------------------------------------------------------------
class DatasetInfo(BaseModel):
    id: int
    filename: str
    uploaded_at: str
    n_rows: Optional[int] = None
    n_features: Optional[int] = None
    status: str


class DatasetUploadResponse(BaseModel):
    dataset_id: int
    filename: str
    n_rows: int
    n_columns: int
    message: str


# ----------------------------------------------------------------------
# Prediction
# ----------------------------------------------------------------------
class PredictRequest(BaseModel):
    """Single-sample prediction: arbitrary feature fields."""
    features: Dict[str, Any] = Field(
        ..., description="Feature name -> value mapping (raw CSV columns)"
    )


class PredictionResult(BaseModel):
    attack_class: int
    attack_name: str
    confidence: float
    ood_score: float
    decision: str
    reason: str
    prediction_id: Optional[int] = None


class BatchPredictResponse(BaseModel):
    dataset_id: int
    filename: str
    n_rows: int
    decision_counts: Dict[str, int]
    results: List[PredictionResult]
    truncated: bool
    message: str


# ----------------------------------------------------------------------
# History
# ----------------------------------------------------------------------
class PredictionRecord(BaseModel):
    id: int
    dataset_id: Optional[int]
    timestamp: str
    src_ip: Optional[str]
    dst_ip: Optional[str]
    proto: Optional[str]
    attack_class: Optional[int]
    attack_name: Optional[str]
    confidence: Optional[float]
    ood_score: Optional[float]
    decision: Optional[str]
    reason: Optional[str]


class HistoryResponse(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    items: List[PredictionRecord]


# ----------------------------------------------------------------------
# Dashboard
# ----------------------------------------------------------------------
class DashboardSummary(BaseModel):
    total_predictions: int
    total_datasets: int
    decision_counts: Dict[str, int]
    attack_counts: Dict[str, int]


class DistributionItem(BaseModel):
    name: str
    count: int


class TimelineItem(BaseModel):
    date: str
    count: int


# ----------------------------------------------------------------------
# Model info
# ----------------------------------------------------------------------
class ModelInfo(BaseModel):
    model_type: str
    n_features: int
    classes: Dict[str, str]
    thresholds: Dict[str, float]
    trained_on: str


class MetricsResponse(BaseModel):
    classification: Dict[str, Any]
    ood: Dict[str, Any]
    decision: Dict[str, Any]
