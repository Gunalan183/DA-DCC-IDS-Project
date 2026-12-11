"""
Phase 13 admin endpoints: model versions, experiments, audit log.
"""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel

from backend.app import database

router = APIRouter()


class ModelVersionIn(BaseModel):
    version: str
    track: str
    artifact_path: str
    metrics: Optional[dict] = None
    git_commit: Optional[str] = None
    is_active: bool = False


class ExperimentIn(BaseModel):
    name: str
    description: Optional[str] = None
    config: Optional[dict] = None


class AuditQuery(BaseModel):
    pass


@router.get("/models/versions")
def list_model_versions(track: Optional[str] = Query(None)):
    return database.list_model_versions(track)


@router.post("/models/versions")
def register_model_version(body: ModelVersionIn, request: Request):
    mid = database.insert_model_version(
        body.version, body.track, body.artifact_path,
        metrics=body.metrics, git_commit=body.git_commit,
        is_active=body.is_active,
    )
    database.insert_audit_log(
        "register_model", detail=f"{body.track}:{body.version}",
        ip=request.client.host if request.client else None,
    )
    return {"id": mid}


@router.get("/experiments")
def list_experiments():
    return database.list_experiments()


@router.post("/experiments")
def create_experiment(body: ExperimentIn):
    eid = database.insert_experiment(body.name, body.description, body.config)
    return {"id": eid}


@router.post("/experiments/{exp_id}/finish")
def finish_experiment(exp_id: int, status: str, metrics: Optional[dict] = None):
    database.finish_experiment(exp_id, status, metrics)
    return {"ok": True}


@router.get("/audit")
def audit_log(limit: int = Query(100, le=1000)):
    with database.get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]
