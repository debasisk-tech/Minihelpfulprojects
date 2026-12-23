"""FastAPI application entry point for ecommerce-bug-reporting-agent."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.api.bug_creation_routes import router as bug_creation_router
from src.api.routes import router

app = FastAPI(
    title="AI Bug Reporting Assistant API",
    version="1.0.0",
    description=(
        "Semantic search & triage backend for a hypothetical Myntra e-commerce bug reporting case study "
        "(100% synthetic educational data; not affiliated with Myntra.com)."
    ),
)

_raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501")
_allowed_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def verify_optional_api_key(request: Request, call_next):
    expected_key = os.getenv("BACKEND_API_KEY", "").strip()
    if expected_key and request.url.path != "/health" and request.method != "OPTIONS":
        if request.headers.get("X-API-Key", "") != expected_key:
            return JSONResponse(status_code=401, content={"detail": "Invalid or missing X-API-Key header."})
    return await call_next(request)


app.include_router(router)
app.include_router(bug_creation_router)
