"""FastAPI backend for the DeepEval Dashboard (port 8203)."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from datasets.store import dataset_store
from llm_providers.judge import get_groq_api_key, get_judge_model_name
from metrics_catalog import METRICS_BY_ID, METRIC_SPECS, evaluate_card
from targets.chatbot import ChatbotTarget
from targets.rag import RagTarget

DASHBOARD_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(DASHBOARD_DIR / "templates"))

app = FastAPI(title="DeepEval Dashboard", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=str(DASHBOARD_DIR / "static")), name="static")

# In-memory session totals (resettable from header)
_SESSION_TOTALS: dict[str, int] = {
    "target_tokens": 0,
    "judge_tokens": 0,
    "total_tokens": 0,
    "judge_calls": 0,
}
_LAST_RESULTS: dict[str, dict[str, Any]] = {}


class RunCardRequest(BaseModel):
    metric_id: str
    target: str | None = None  # "chatbot" | "rag" | None (use card default)
    limit: int | None = 3


class SaveDatasetRequest(BaseModel):
    section: str
    items: list[dict[str, Any]]


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    cards = [
        {
            "id": m.id,
            "card_number": m.card_number,
            "name": m.name,
            "category": m.category,
            "default_target": m.default_target,
            "threshold": m.threshold,
            "description": m.description,
            "test_file": m.test_file,
        }
        for m in METRIC_SPECS
    ]
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "cards": cards,
            "judge_model": get_judge_model_name(),
            "groq_configured": bool(get_groq_api_key()),
        },
    )


@app.get("/api/status")
def status():
    chatbot = ChatbotTarget()
    rag = RagTarget()
    chatbot_ok = chatbot.is_live()
    rag_ok = rag.is_live()
    return {
        "chatbot": {"url": chatbot.base_url, "live": chatbot_ok},
        "rag": {"url": rag.base_url, "live": rag_ok, "chunks": rag.chunk_count()},
        "judge": {"model": get_judge_model_name(), "configured": bool(get_groq_api_key())},
        "session_totals": _SESSION_TOTALS,
        "cached_results": _LAST_RESULTS,
    }


@app.post("/api/rag/seed")
def seed_rag():
    try:
        return RagTarget().seed(reset=True)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to seed RAG Explorer: {exc}") from exc


@app.post("/api/run")
def run_card(req: RunCardRequest):
    if req.metric_id not in METRICS_BY_ID:
        raise HTTPException(status_code=404, detail=f"Unknown metric_id: {req.metric_id}")

    limit = req.limit if (req.limit is None or req.limit > 0) else 3
    res = evaluate_card(
        metric_id=req.metric_id,
        target_override=req.target if req.target in {"chatbot", "rag"} else None,
        limit=limit,
    )
    payload = res.to_dict()
    _LAST_RESULTS[req.metric_id] = payload
    _SESSION_TOTALS["target_tokens"] += res.target_tokens
    _SESSION_TOTALS["judge_tokens"] += res.judge_tokens
    _SESSION_TOTALS["total_tokens"] += res.total_tokens
    _SESSION_TOTALS["judge_calls"] += res.judge_calls
    return {"result": payload, "session_totals": _SESSION_TOTALS}


@app.post("/api/session/reset")
def reset_session():
    for k in _SESSION_TOTALS:
        _SESSION_TOTALS[k] = 0
    _LAST_RESULTS.clear()
    return {"session_totals": _SESSION_TOTALS}


@app.get("/api/datasets")
def get_datasets():
    return dataset_store.load_all()


@app.post("/api/datasets")
def save_dataset(req: SaveDatasetRequest):
    try:
        path = dataset_store.save_section(req.section, req.items)
        return {"saved": True, "section": req.section, "count": len(req.items), "path": str(path)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/datasets/reset")
def reset_datasets():
    dataset_store.reset()
    return {"reset": True, "datasets": dataset_store.load_all()}
