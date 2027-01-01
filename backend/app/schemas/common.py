"""Common error and pagination schemas."""

from typing import Any, Dict, Optional
from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str
    error_code: str = "ERROR"
    context: Optional[Dict[str, Any]] = None


class PaginatedMeta(BaseModel):
    total: int
    page: int
    page_size: int
