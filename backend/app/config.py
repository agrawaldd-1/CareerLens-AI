"""Application configuration and environment validation."""

from functools import lru_cache
from typing import List, Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Validated application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CareerLens AI"
    app_env: str = Field(default="development")
    secret_key: str = Field(default="dev-insecure-secret-key-change-in-production-32chars")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=60, ge=5, le=1440)

    mongodb_uri: str = Field(default="")
    mongodb_db_name: str = Field(default="careerlens_ai")

    allowed_origins: str = Field(default="http://localhost:5173,http://127.0.0.1:5173")
    artifacts_dir: str = Field(default="./artifacts")
    inference_profile: Literal["full", "lightweight"] = Field(default="full")

    max_upload_size_mb: int = Field(default=5, ge=1, le=20)
    max_batch_size: int = Field(default=5, ge=1, le=10)
    rate_limit_requests: int = Field(default=60, ge=5, le=1000)
    rate_limit_window_seconds: int = Field(default=60, ge=10, le=3600)

    onnx_intra_op_threads: int = Field(default=1, ge=1, le=8)
    onnx_inter_op_threads: int = Field(default=1, ge=1, le=4)
    onnx_enable_cpu_mem_arena: bool = Field(default=False)
    onnx_enable_mem_pattern: bool = Field(default=False)
    max_concurrent_inferences: int = Field(default=1, ge=1, le=16)
    inference_queue_timeout_seconds: float = Field(default=10.0, ge=0.1, le=60.0)

    # Optional Gemini integration (disabled by default)
    gemini_enabled: bool = Field(default=False)
    gemini_api_key: str = Field(default="")

    # Controls whether pretrained SBERT is downloaded on startup
    load_pretrained_sbert: bool = Field(default=False)

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    return Settings()
