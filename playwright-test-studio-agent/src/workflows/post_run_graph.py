"""LangGraph post-run conditional-edge workflow (Mock / Learning Mode only)."""
from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class TriageState(TypedDict, total=False):
    test_name: str
    status: str
    duration_ms: float
    reruns: int
    error: str
    route: str
    action: str
    mock_payload: dict[str, Any]


def read_result(state: TriageState) -> dict[str, Any]:
    """Normalize incoming Playwright test result fields."""
    raw_status = str(state.get("status", "failed")).strip().lower()
    if raw_status not in ("passed", "failed", "flaky"):
        raw_status = "failed"
    return {"status": raw_status}


def route_by_status(state: TriageState) -> Literal["passed", "failed", "flaky"]:
    """Route test result by status: passed -> log_pass, failed -> mock_file_bug, flaky -> mock_quarantine."""
    status = state.get("status", "failed")
    return status if status in ("passed", "failed", "flaky") else "flaky"


def log_pass(state: TriageState) -> dict[str, Any]:
    return {
        "route": "log_pass",
        "action": "Logged as GREEN — no action needed.",
        "mock_payload": {},
    }


def mock_file_bug(state: TriageState) -> dict[str, Any]:
    name = state.get("test_name", "unknown_test")
    err_tail = (state.get("error") or "Assertion failed").splitlines()[-1][:240]
    return {
        "route": "mock_file_bug",
        "action": f"[MOCK] Drafted Jira bug for {name} (learning mode — no Jira ticket created)",
        "mock_payload": {
            "mode": "MOCK_LEARNING_ONLY",
            "issue_type": "Bug",
            "summary": f"[MOCK][TTACart] Failure in {name}",
            "priority": "High",
            "error_excerpt": err_tail,
            "duration_ms": state.get("duration_ms", 0.0),
        },
    }


def mock_quarantine(state: TriageState) -> dict[str, Any]:
    name = state.get("test_name", "unknown_test")
    reruns = state.get("reruns", 1)
    return {
        "route": "mock_quarantine",
        "action": f"[MOCK] {name} flagged for quarantine & nightly rerun (passed after {reruns} retry)",
        "mock_payload": {
            "mode": "MOCK_LEARNING_ONLY",
            "quarantine_tag": "@flaky-nightly",
            "recommended_retries": 2,
            "observed_reruns": reruns,
        },
    }


def build_post_run_graph():
    """Compile the LangGraph conditional-edge post-run workflow."""
    builder = StateGraph(TriageState)
    builder.add_node("read_result", read_result)
    builder.add_node("log_pass", log_pass)
    builder.add_node("mock_file_bug", mock_file_bug)
    builder.add_node("mock_quarantine", mock_quarantine)

    builder.add_edge(START, "read_result")
    builder.add_conditional_edges(
        "read_result",
        route_by_status,
        {
            "passed": "log_pass",
            "failed": "mock_file_bug",
            "flaky": "mock_quarantine",
        },
    )
    for leaf in ("log_pass", "mock_file_bug", "mock_quarantine"):
        builder.add_edge(leaf, END)

    return builder.compile()


POST_RUN_GRAPH = build_post_run_graph()


def get_graph_mermaid() -> str:
    """Return Mermaid diagram string for the compiled LangGraph workflow."""
    return POST_RUN_GRAPH.get_graph().draw_mermaid()


def run_post_triage_workflow(summary_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Invoke the compiled LangGraph workflow for every executed test row."""
    outputs: list[dict[str, Any]] = []
    for row in summary_rows:
        result = POST_RUN_GRAPH.invoke(
            {
                "test_name": row.get("name", ""),
                "status": row.get("status", "failed"),
                "duration_ms": row.get("duration_ms", 0.0),
                "reruns": row.get("reruns", 0),
                "error": row.get("error", ""),
            }
        )
        outputs.append(
            {
                "test_name": result.get("test_name", ""),
                "status": result.get("status", ""),
                "route": result.get("route", ""),
                "action": result.get("action", ""),
                "mock_payload": result.get("mock_payload", {}),
            }
        )
    return outputs
