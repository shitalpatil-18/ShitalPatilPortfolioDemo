"""
Security middleware for the Python AI agent service.

Enforces:
  1. Internal API key validation  — only Spring Boot (service identity) may call this service.
     The agent service is NOT publicly accessible (Azure Container Apps internal ingress).
     This key check is defence-in-depth in case of misconfiguration.
  2. Request size limit           — prevents memory exhaustion.
  3. Content-Type enforcement     — JSON only on POST endpoints.
  4. Security response headers    — applied to every response.
"""

import hashlib
import hmac
import logging
import os

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

log = logging.getLogger(__name__)

INTERNAL_API_KEY: str = os.getenv("AGENT_INTERNAL_API_KEY", "")
MAX_REQUEST_BYTES: int = 64 * 1024  # 64 KB

SECURITY_HEADERS = {
    "X-Content-Type-Options":    "nosniff",
    "X-Frame-Options":           "DENY",
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
    "Referrer-Policy":           "no-referrer",
    "Cache-Control":             "no-store",
}

# Paths that bypass API key check (health probe only)
PUBLIC_PATHS = {"/health", "/docs", "/openapi.json"}


class SecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        if not INTERNAL_API_KEY:
            log.warning(
                "AGENT_INTERNAL_API_KEY is not set — all requests will be rejected. "
                "Set this env var before starting the service."
            )

    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        # --- 1. Security headers on every response ---
        if path in PUBLIC_PATHS or request.method == "OPTIONS":
            response = await call_next(request)
            _add_security_headers(response)
            return response

        # --- 2. Content-Type check for mutating requests ---
        if request.method in ("POST", "PUT", "PATCH"):
            ct = request.headers.get("content-type", "")
            if "application/json" not in ct:
                return _reject(415, "Content-Type must be application/json")

        # --- 3. Request size limit ---
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > MAX_REQUEST_BYTES:
            return _reject(413, "Request body too large")

        # --- 4. Internal API key validation (constant-time) ---
        provided_key = request.headers.get("x-internal-api-key", "")
        if not _constant_time_equal(provided_key, INTERNAL_API_KEY):
            log.warning("Rejected request to %s — invalid or missing X-Internal-Api-Key", path)
            return _reject(401, "Unauthorized")

        response = await call_next(request)
        _add_security_headers(response)
        return response


def _constant_time_equal(a: str, b: str) -> bool:
    """Use hmac.compare_digest to prevent timing attacks."""
    if not a or not b:
        return False
    return hmac.compare_digest(
        hashlib.sha256(a.encode()).digest(),
        hashlib.sha256(b.encode()).digest(),
    )


def _add_security_headers(response: Response) -> None:
    for key, value in SECURITY_HEADERS.items():
        response.headers[key] = value


def _reject(status: int, message: str) -> JSONResponse:
    resp = JSONResponse(status_code=status, content={"error": message})
    _add_security_headers(resp)
    return resp
