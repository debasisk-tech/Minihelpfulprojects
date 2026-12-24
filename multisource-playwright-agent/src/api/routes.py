"""API routes for transcription, Jira fetching, parallel LangChain+Playwright execution, history, and email."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from src.executor.playwright_runner import (
    ExecutionItemResult,
    execute_ai_plans_parallel,
    run_existing_pytest_suite,
)
from src.jira.jira_fetcher import fetch_jira_issues
from src.orchestrator.langchain_planner import plan_many_async
from src.reporting.ai_summarizer import generate_consolidated_summary
from src.reporting.email_sender import send_report_email
from src.reporting.report_builder import build_consolidated_html_report, list_run_history
from src.sources.voice_transcriber import transcribe_audio_bytes
from src.utils.config import REPORTS_DIR, get_groq_api_key, get_jira_config, get_smtp_config

router = APIRouter()

EXISTING_TESTS_CATALOG = [
    {"id": "EX-01", "nodeid": "tests/test_ttacart_pass.py::test_auth_standard_login", "category": "pass", "title": "Standard user login"},
    {"id": "EX-02", "nodeid": "tests/test_ttacart_pass.py::test_auth_locked_out_user", "category": "pass", "title": "Locked out user error"},
    {"id": "EX-03", "nodeid": "tests/test_ttacart_pass.py::test_auth_logout_redirect", "category": "pass", "title": "Logout clears session"},
    {"id": "EX-04", "nodeid": "tests/test_ttacart_pass.py::test_inv_six_products_visible", "category": "pass", "title": "All 6 products visible"},
    {"id": "EX-05", "nodeid": "tests/test_ttacart_pass.py::test_inv_sort_price_low_to_high", "category": "pass", "title": "Sort price low to high"},
    {"id": "EX-06", "nodeid": "tests/test_ttacart_pass.py::test_inv_add_and_remove_badge", "category": "pass", "title": "Cart badge add/remove"},
    {"id": "EX-07", "nodeid": "tests/test_ttacart_pass.py::test_cart_checkout_validation", "category": "pass", "title": "Checkout Step 1 validation"},
    {"id": "EX-08", "nodeid": "tests/test_ttacart_pass.py::test_checkout_8_percent_tax_total", "category": "pass", "title": "Checkout 8% tax math"},
    {"id": "EX-09", "nodeid": "tests/test_ttacart_pass.py::test_checkout_complete_clears_cart", "category": "pass", "title": "Complete order clears cart"},
    {"id": "EX-10", "nodeid": "tests/test_ttacart_fail.py::test_fail_problem_user_image_swap", "category": "fail", "title": "Bug: problem_user SVG swap"},
    {"id": "EX-11", "nodeid": "tests/test_ttacart_fail.py::test_fail_problem_user_sort_broken", "category": "fail", "title": "Bug: problem_user broken sort"},
    {"id": "EX-12", "nodeid": "tests/test_ttacart_fail.py::test_fail_empty_cart_allows_checkout", "category": "fail", "title": "Bug: empty cart allows checkout"},
    {"id": "EX-13", "nodeid": "tests/test_ttacart_flaky.py::test_flaky_error_user_add_backpack", "category": "flaky", "title": "Flaky: error_user add backpack"},
    {"id": "EX-14", "nodeid": "tests/test_ttacart_flaky.py::test_flaky_error_user_add_two_items", "category": "flaky", "title": "Flaky: error_user add 2 items"},
    {"id": "EX-15", "nodeid": "tests/test_ttacart_flaky.py::test_flaky_error_user_toggle_cart", "category": "flaky", "title": "Flaky: error_user toggle cart"},
]


class ExistingRunRequest(BaseModel):
    nodeids: list[str] = Field(..., min_length=1)
    headed: bool = False
    slowmo: int = 100
    retries: int = 1
    recipient_email: str = ""


class AiPlanItem(BaseModel):
    source_id: str
    source_type: str  # voice | text | jira_bug | jira_task | jira_story
    title: str
    instruction_text: str


class AiRunRequest(BaseModel):
    items: list[AiPlanItem] = Field(..., min_length=1)
    headed: bool = False
    slowmo: int = 100
    recipient_email: str = ""


class EmailReportRequest(BaseModel):
    recipient_email: str
    run_id: str
    html_report_path: str
    summary_text: str = "Playwright QA Execution Report"


def _format_run_response(
    run_id: str,
    source_mode: str,
    headed: bool,
    results: list[ExecutionItemResult],
    html_path: Path,
    recipient_email: str,
    ai_summary: str,
) -> dict[str, Any]:
    total = len(results)
    passed = sum(1 for r in results if r.status == "passed")
    failed = sum(1 for r in results if r.status == "failed")
    flaky = sum(1 for r in results if r.status == "flaky")
    summary_text = f"{passed}/{total} passed, {failed} failed, {flaky} flaky\n\nAI Summary:\n{ai_summary}"

    email_status = None
    if recipient_email.strip():
        try:
            email_status = send_report_email(
                recipient_email=recipient_email,
                run_id=run_id,
                html_report_path=html_path,
                summary_text=summary_text,
            )
        except Exception as exc:
            email_status = {"status": "error", "detail": str(exc)}

    return {
        "run_id": run_id,
        "source_mode": source_mode,
        "headed": headed,
        "total": total,
        "passed": passed,
        "failed": failed,
        "flaky": flaky,
        "ai_summary": ai_summary,
        "html_report_path": str(html_path),
        "email_status": email_status,
        "results": [r.model_dump() for r in results],
    }


@router.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "groq_configured": bool(get_groq_api_key()),
        "jira_configured": get_jira_config().is_configured,
        "jira_project": get_jira_config().project_key,
        "smtp_configured": get_smtp_config().is_configured,
    }


@router.post("/api/transcribe")
async def transcribe_voice(file: UploadFile = File(...)) -> dict[str, str]:
    data = await file.read()
    try:
        text = transcribe_audio_bytes(data, filename=file.filename or "voice.wav")
        return {"transcript": text}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/jira/issues")
def get_jira_issues(issue_type: str = Query(default="all")) -> dict[str, Any]:
    try:
        items = fetch_jira_issues(issue_type=None if issue_type.lower() == "all" else issue_type)
        return {"count": len(items), "issues": [i.model_dump() for i in items]}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Jira fetch failed: {exc}") from exc


@router.get("/api/tests/existing")
def list_existing_tests() -> dict[str, Any]:
    return {"count": len(EXISTING_TESTS_CATALOG), "tests": EXISTING_TESTS_CATALOG}


@router.post("/api/execute/existing")
def execute_existing(req: ExistingRunRequest) -> dict[str, Any]:
    run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")
    results = run_existing_pytest_suite(
        nodeids=req.nodeids,
        run_id=run_id,
        headed=req.headed,
        slowmo=req.slowmo,
        retries=req.retries,
    )
    ai_summary = generate_consolidated_summary(results, "existing_pytest")
    html_path = build_consolidated_html_report(run_id, "existing_pytest", req.headed, results, ai_summary=ai_summary)
    return _format_run_response(run_id, "existing_pytest", req.headed, results, html_path, req.recipient_email, ai_summary)


@router.post("/api/execute/ai")
async def execute_ai(req: AiRunRequest) -> dict[str, Any]:
    run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")
    plans = await plan_many_async([it.model_dump() for it in req.items])
    rejected = [p for p in plans if not p.is_in_scope]
    if rejected:
        raise HTTPException(
            status_code=400,
            detail=rejected[0].rejection_reason
            or "Out of scope: Please strictly ask questions or give commands related to running Playwright test cases.",
        )
    results = await execute_ai_plans_parallel(
        plans=plans,
        run_id=run_id,
        headed=req.headed,
        slowmo=req.slowmo,
    )
    source_mode = req.items[0].source_type if len(req.items) == 1 else "multi_parallel"
    ai_summary = generate_consolidated_summary(results, source_mode)
    html_path = build_consolidated_html_report(run_id, source_mode, req.headed, results, ai_summary=ai_summary)
    return _format_run_response(run_id, source_mode, req.headed, results, html_path, req.recipient_email, ai_summary)


@router.post("/api/email-report")
def email_existing_report(req: EmailReportRequest) -> dict[str, str]:
    try:
        return send_report_email(
            recipient_email=req.recipient_email,
            run_id=req.run_id,
            html_report_path=Path(req.html_report_path),
            summary_text=req.summary_text,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/history")
def get_history(limit: int = Query(default=20, ge=1, le=100)) -> dict[str, Any]:
    return {"runs": list_run_history(limit=limit)}


@router.get("/api/reports/{run_id}", response_class=HTMLResponse)
def get_html_report(run_id: str) -> HTMLResponse:
    safe_id = Path(run_id).name
    report_file = REPORTS_DIR / f"{safe_id}_report.html"
    if not report_file.exists():
        raise HTTPException(status_code=404, detail=f"Report not found for {safe_id}")
    return HTMLResponse(content=report_file.read_text(encoding="utf-8"))
