"""FastAPI entry point for the AI-Powered Multi-Source Playwright Test Platform."""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.api.routes import router

app = FastAPI(
    title="Multi-Source Playwright Test Execution & Reporting API",
    version="1.0.0",
    description="Voice, Plain Text, Existing Pytest, and Parallel Jira Story/Task/Bug Playwright Runner.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(router)
