"""
Smart Recipe Assistant — AI Agent Service entry point.
"""

from dotenv import load_dotenv
load_dotenv()  # local dev only; no-op in Azure (env vars injected by Container Apps)

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage

from api.routes import router
from middleware.security import SecurityMiddleware

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
# Never log DEBUG in production — prompts/responses may contain PII
logging.getLogger("anthropic").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

_log = logging.getLogger(__name__)


async def _warmup_llm() -> None:
    """Send a 1-token request to pre-establish the Anthropic TLS connection."""
    try:
        llm = ChatAnthropic(
            model=os.getenv("MODEL_NAME", "claude-sonnet-4-6"),
            max_tokens=1,
            api_key=os.getenv("ANTHROPIC_API_KEY"),
        )
        await asyncio.to_thread(llm.invoke, [HumanMessage(content="hi")])
        _log.info("LLM warmup complete.")
    except Exception as exc:
        _log.warning("LLM warmup failed (non-fatal): %s", exc)


@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(_warmup_llm())
    yield


app = FastAPI(
    title="Recipe Assistant — AI Agent Service",
    description="LangChain + LangGraph multi-agent backend",
    version="0.1.0",
    lifespan=lifespan,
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
