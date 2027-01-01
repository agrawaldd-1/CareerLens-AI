"""In-memory sliding-window rate limiter and security headers middleware."""

import time
from collections import defaultdict, deque
from typing import Deque, Dict
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Adds security headers and enforces per-IP rate limiting."""

    def __init__(self, app):
        super().__init__(app)
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next) -> Response:
        settings = get_settings()
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()
        window = settings.rate_limit_window_seconds
        limit = settings.rate_limit_requests

        dq = self._hits[client_ip]
        while dq and dq[0] <= now - window:
            dq.popleft()

        if len(dq) >= limit and request.url.path not in ("/health", "/ready"):
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please retry shortly.", "error_code": "RATE_LIMITED"},
            )
        dq.append(now)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
