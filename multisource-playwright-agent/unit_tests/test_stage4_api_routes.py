"""Stage 4 Tests: FastAPI Backend Routes (/health, /api/tests/existing, /api/execute/ai, /api/history)."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.api.main import app
from src.executor.playwright_runner import ExecutionItemResult
from src.orchestrator.langchain_planner import OUT_OF_SCOPE_MSG


def test_stage4_health_and_existing_catalog():
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    ex = client.get("/api/tests/existing")
    assert ex.status_code == 200
    assert ex.json()["count"] == 15


def test_stage4_execute_ai_blocks_out_of_scope_with_400():
    client = TestClient(app)
    resp = client.post(
        "/api/execute/ai",
        json={
            "items": [{"source_id": "T1", "source_type": "text", "title": "Poem", "instruction_text": "Write a poem about cats"}],
            "headed": False,
        },
    )
    assert resp.status_code == 400
    assert OUT_OF_SCOPE_MSG in resp.json()["detail"]


def test_stage4_execute_ai_runs_mocked_playwright_and_returns_report(tmp_path: Path):
    client = TestClient(app)
    mock_res = [
        ExecutionItemResult(
            item_id="VOICE-01",
            source_type="voice",
            title="Login test",
            status="passed",
            duration_ms=300.0,
            logs=["OK: login"],
        )
    ]
    with (
        patch("src.orchestrator.langchain_planner.get_groq_api_key", return_value=""),
        patch("src.api.routes.execute_ai_plans_parallel", new=AsyncMock(return_value=mock_res)),
        patch("src.reporting.report_builder.REPORTS_DIR", tmp_path),
        patch("src.reporting.report_builder.HISTORY_DB_PATH", tmp_path / "h.db"),
    ):
        resp = client.post(
            "/api/execute/ai",
            json={
                "items": [{"source_id": "VOICE-01", "source_type": "voice", "title": "Login", "instruction_text": "Verify standard_user login"}],
                "headed": False,
            },
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1 and data["passed"] == 1
    assert Path(data["html_report_path"]).exists()
