"""
Unit tests for SecurityMiddleware and helper functions.

Creates a minimal FastAPI app with SecurityMiddleware attached so we can
test auth, content-type, size, and header logic in isolation.
"""

import pytest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient

from middleware.security import _constant_time_equal, SECURITY_HEADERS

TEST_KEY = "test-internal-key-for-middleware"


def make_app() -> FastAPI:
    """Minimal app with SecurityMiddleware and a few test routes."""
    from middleware.security import SecurityMiddleware

    app = FastAPI()
    app.add_middleware(SecurityMiddleware)

    @app.get("/health")
    async def health():
        return {"status": "UP"}

    @app.post("/chat")
    async def chat():
        return {"ok": True}

    @app.get("/protected")
    async def protected():
        return {"secret": "data"}

    return app


@pytest.fixture
def client():
    with patch("middleware.security.INTERNAL_API_KEY", TEST_KEY):
        app = make_app()
        with TestClient(app) as c:
            yield c


# ---------------------------------------------------------------------------
# Public paths bypass API key check
# ---------------------------------------------------------------------------

def test_health_endpoint_needs_no_api_key(client):
    response = client.get("/health")
    assert response.status_code == 200


def test_docs_endpoint_bypasses_auth(client):
    """The /docs path is in PUBLIC_PATHS."""
    response = client.get("/docs")
    # May return 404 (docs disabled) but should NOT return 401
    assert response.status_code != 401


def test_openapi_json_bypasses_auth(client):
    response = client.get("/openapi.json")
    assert response.status_code != 401


# ---------------------------------------------------------------------------
# API key validation
# ---------------------------------------------------------------------------

def test_missing_api_key_returns_401(client):
    response = client.post(
        "/chat",
        json={"message": "hello"},
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 401


def test_wrong_api_key_returns_401(client):
    response = client.post(
        "/chat",
        json={"message": "hello"},
        headers={"Content-Type": "application/json", "X-Internal-Api-Key": "wrong-key"},
    )
    assert response.status_code == 401


def test_correct_api_key_passes_through(client):
    response = client.post(
        "/chat",
        json={"message": "hello"},
        headers={"Content-Type": "application/json", "X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 200


def test_correct_api_key_on_get_endpoint(client):
    response = client.get(
        "/protected",
        headers={"X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 200


def test_401_response_body_has_error_field(client):
    response = client.post(
        "/chat",
        json={},
        headers={"Content-Type": "application/json"},
    )
    assert "error" in response.json()


# ---------------------------------------------------------------------------
# Content-Type enforcement (POST/PUT/PATCH only)
# ---------------------------------------------------------------------------

def test_wrong_content_type_on_post_returns_415(client):
    response = client.post(
        "/chat",
        content=b"raw body",
        headers={"Content-Type": "text/plain", "X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 415


def test_form_encoded_content_type_returns_415(client):
    response = client.post(
        "/chat",
        content=b"key=value",
        headers={"Content-Type": "application/x-www-form-urlencoded", "X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 415


def test_json_content_type_accepted(client):
    response = client.post(
        "/chat",
        json={"message": "hello"},
        headers={"Content-Type": "application/json", "X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 200


def test_content_type_not_enforced_on_get(client):
    """GET requests have no body — Content-Type check should be skipped."""
    response = client.get(
        "/protected",
        headers={"X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Request size limit
# ---------------------------------------------------------------------------

def test_oversized_request_returns_413(client):
    # Content-Length header > 64 KB should be rejected before body is read
    large_size = str(65 * 1024)
    response = client.post(
        "/chat",
        content=b"x" * 100,   # actual body is small — only the header matters
        headers={
            "Content-Type": "application/json",
            "X-Internal-Api-Key": TEST_KEY,
            "Content-Length": large_size,
        },
    )
    assert response.status_code == 413


def test_request_within_size_limit_is_accepted(client):
    response = client.post(
        "/chat",
        json={"message": "short message"},
        headers={"Content-Type": "application/json", "X-Internal-Api-Key": TEST_KEY},
    )
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Security headers present on all responses
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("header", list(SECURITY_HEADERS.keys()))
def test_security_header_on_public_path(client, header):
    response = client.get("/health")
    assert header in response.headers


@pytest.mark.parametrize("header", list(SECURITY_HEADERS.keys()))
def test_security_header_on_protected_path(client, header):
    response = client.post(
        "/chat",
        json={"message": "hello"},
        headers={"Content-Type": "application/json", "X-Internal-Api-Key": TEST_KEY},
    )
    assert header in response.headers


@pytest.mark.parametrize("header", list(SECURITY_HEADERS.keys()))
def test_security_header_on_rejected_401(client, header):
    """Even rejected responses should carry security headers."""
    response = client.post("/chat", json={}, headers={"Content-Type": "application/json"})
    assert header in response.headers


# ---------------------------------------------------------------------------
# _constant_time_equal helper
# ---------------------------------------------------------------------------

def test_equal_keys_return_true():
    assert _constant_time_equal("secret-key-123", "secret-key-123") is True


def test_different_keys_return_false():
    assert _constant_time_equal("correct-key", "wrong-key") is False


def test_empty_first_arg_returns_false():
    assert _constant_time_equal("", "some-key") is False


def test_empty_second_arg_returns_false():
    assert _constant_time_equal("some-key", "") is False


def test_both_empty_returns_false():
    """Empty keys should never be considered a match — avoids misconfiguration."""
    assert _constant_time_equal("", "") is False


def test_prefix_match_is_not_equal():
    """A key that is a prefix of the expected key must not match."""
    assert _constant_time_equal("short", "short-and-longer") is False


def test_case_sensitive_comparison():
    assert _constant_time_equal("SecretKey", "secretkey") is False


# ---------------------------------------------------------------------------
# OPTIONS preflight bypasses auth (CORS preflight)
# ---------------------------------------------------------------------------

def test_options_request_bypasses_api_key_check(client):
    response = client.options("/chat")
    assert response.status_code != 401
