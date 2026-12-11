"""
DA-DCC-IDS FastAPI application entry point.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app import database, state
from backend.app.config import API_TITLE, API_VERSION
from backend.app.routes import (
    admin,
    dashboard,
    dataset,
    health,
    history,
    model_info,
    prediction,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: DB schema + ML models
    database.init_db()
    state.load_models()
    yield
    # Shutdown: nothing to clean up


app = FastAPI(title=API_TITLE, version=API_VERSION, lifespan=lifespan)

# CORS - allow the React dev server (prototype: permissive)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api", tags=["health"])
app.include_router(dataset.router, prefix="/api/dataset", tags=["dataset"])
app.include_router(prediction.router, prefix="/api", tags=["prediction"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["dashboard"])
app.include_router(history.router, prefix="/api/history", tags=["history"])
app.include_router(model_info.router, prefix="/api/model", tags=["model"])
app.include_router(admin.router, prefix="/api", tags=["admin"])
