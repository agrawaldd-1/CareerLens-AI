"""MongoDB Atlas connectivity using PyMongo Async (AsyncMongoClient)."""

import logging
from typing import Any, Optional
from pymongo import AsyncMongoClient, ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

from app.config import get_settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages PyMongo Async client, database handle, and collection indexes."""

    def __init__(self) -> None:
        self.client: Optional[AsyncMongoClient] = None
        self.db: Optional[Any] = None
        self.connected: bool = False

    async def connect(self) -> None:
        settings = get_settings()
        if not settings.mongodb_uri:
            logger.warning("MONGODB_URI is not configured; database is disconnected.")
            self.connected = False
            return

        try:
            self.client = AsyncMongoClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=5000,
            )
            self.db = self.client[settings.mongodb_db_name]
            await self.client.admin.command("ping")
            await self._ensure_indexes()
            self.connected = True
            logger.info("Connected to MongoDB Atlas database '%s'.", settings.mongodb_db_name)
        except PyMongoError as exc:
            logger.error("Failed to connect to MongoDB Atlas: %s", exc)
            self.connected = False

    async def _ensure_indexes(self) -> None:
        if self.db is None:
            return
        await self.db["users"].create_index([("email", ASCENDING)], unique=True)
        await self.db["resumes"].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)])
        await self.db["job_descriptions"].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)])
        await self.db["analyses"].create_index([("owner_id", ASCENDING), ("created_at", DESCENDING)])
        await self.db["recommendations"].create_index([("owner_id", ASCENDING), ("analysis_id", ASCENDING)])
        await self.db["embeddings"].create_index([("owner_id", ASCENDING), ("source_doc_id", ASCENDING)])
        await self.db["model_metrics"].create_index([("model_version", ASCENDING), ("task_type", ASCENDING)])

    async def disconnect(self) -> None:
        if self.client is not None:
            await self.client.close()
        self.client = None
        self.db = None
        self.connected = False


db_manager = DatabaseManager()


def get_db() -> Any:
    """FastAPI dependency returning the active database handle."""
    return db_manager.db
