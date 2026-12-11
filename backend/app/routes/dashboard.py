"""Dashboard aggregate endpoints."""

from typing import List

from fastapi import APIRouter, Query

from backend.app import database
from backend.app.schemas import (
    DashboardSummary,
    DistributionItem,
    TimelineItem,
)

router = APIRouter()


@router.get("/summary", response_model=DashboardSummary)
def summary() -> DashboardSummary:
    return DashboardSummary(**database.dashboard_summary())


@router.get("/attack-distribution", response_model=List[DistributionItem])
def attack_distribution() -> List[DistributionItem]:
    rows = database.attack_distribution()
    return [DistributionItem(name=r["attack_name"], count=r["count"]) for r in rows]


@router.get("/device-distribution", response_model=List[DistributionItem])
def device_distribution() -> List[DistributionItem]:
    """TON_IoT has no device column; grouped by L4 protocol as proxy."""
    rows = database.proto_distribution()
    return [DistributionItem(name=r["proto"], count=r["count"]) for r in rows]


@router.get("/decision-distribution", response_model=List[DistributionItem])
def decision_distribution() -> List[DistributionItem]:
    rows = database.decision_distribution()
    return [DistributionItem(name=r["decision"], count=r["count"]) for r in rows]


@router.get("/timeline", response_model=List[TimelineItem])
def timeline(days: int = Query(30, ge=1, le=365)) -> List[TimelineItem]:
    return [TimelineItem(**r) for r in database.timeline(days=days)]
