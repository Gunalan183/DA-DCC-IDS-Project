"""Health check endpoint."""

from fastapi import APIRouter

from backend.app import state
from backend.app.config import API_VERSION
from backend.app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        version=API_VERSION,
        model_loaded=state.engine is not None,
        ood_loaded=state.engine is not None and state.engine.ood_detector is not None,
    )
