"""
Smart Recipe Assistant — AI Agent Service entry point.
"""

from dotenv import load_dotenv
load_dotenv()  # local dev only; no-op in Azure (env vars injected by Container Apps)

import logging
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router
from middleware.security import SecurityMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
# Never log DEBUG in production — prompts/responses may contain PII
logging.getLogger("anthropic").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

app = FastAPI(
    title="Recipe Assistant — AI Agent Service",
    description="LangChain + LangGraph multi-agent backend",
    version="0.1.0",
    # Disable interactive docs in production to reduce attack surface
    docs_url="/docs" if os.getenv("ENV", "production") == "development" else None,
    redoc_url=None,
    openapi_url="/openapi.json" if os.getenv("ENV", "production") == "development" else None,
)

# Security middleware runs first (before CORS) — validates X-Internal-Api-Key
app.add_middleware(SecurityMiddleware)

# CORS: allow only the Spring Boot backend origin (service-to-service, not browser)
_allowed_origins = [
    o.strip()
    for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:8080").split(",")
    if o.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["POST", "DELETE"],
    allow_headers=["Content-Type", "X-Internal-Api-Key"],
    allow_credentials=False,
)

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "UP", "service": "recipe-agent-service"}
