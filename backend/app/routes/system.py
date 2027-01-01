"""System health and readiness endpoints."""

from fastapi import APIRouter
from app.database import db_manager
from app.ml.artifact_manager import artifact_manager
from app.ml.semantic_matcher import semantic_engine

router = APIRouter(tags=["System"])


@router.get("/health")
async def health_check():
    return {
        "status": "ok",
        "service": "CareerLens AI API",
        "semantic_model": semantic_engine.active_semantic_model_name,
    }


@router.get("/ready")
async def readiness_check():
    return {
        "status": "ready" if db_manager.connected else "degraded",
        "database_connected": db_manager.connected,
        "artifacts_loaded": artifact_manager.artifacts_loaded,
        "manifest_verified": artifact_manager.manifest_verified,
        "model_version": artifact_manager.model_version,
        "unavailable_reason": artifact_manager.unavailable_reason,
    }
