"""FastAPI application entry point with lifespan artifact & DB management."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import db_manager
from app.middleware.security import SecurityAndRateLimitMiddleware
from app.ml.artifact_manager import artifact_manager
from app.ml.semantic_matcher import semantic_engine
from app.routes import analyses, auth, jobs, models, resumes, system

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    await db_manager.connect()
    if not artifact_manager.artifacts_loaded:
        artifact_manager.load_artifacts()
    semantic_engine.load_sbert_if_enabled()
    if settings.app_env.strip().lower() == "production":
        if not db_manager.connected:
            raise RuntimeError("Production startup aborted: MongoDB database connection is unavailable.")
        if not artifact_manager.artifacts_loaded or not artifact_manager.manifest_verified:
            raise RuntimeError(
                f"Production startup aborted: model artifacts invalid or missing ({artifact_manager.unavailable_reason})."
            )
    yield
    await db_manager.disconnect()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description="Deep Learning Based Resume Intelligence & Semantic Job Matching API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.add_middleware(SecurityAndRateLimitMiddleware)

    app.include_router(system.router)
    app.include_router(auth.router)
    app.include_router(resumes.router)
    app.include_router(jobs.router)
    app.include_router(analyses.router)
    app.include_router(models.router)

    return app


app = create_app()
