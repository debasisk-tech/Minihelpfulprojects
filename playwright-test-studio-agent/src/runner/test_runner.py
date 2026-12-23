"""Subprocess Playwright pytest runner + HTML/JSON report generator."""
from __future__ import annotations

import html
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.llm.studio_assistant import summarize_test_run
from src.utils.config import PROJECT_ROOT, REPORTS_DIR
from src.workflows.post_run_graph import run_post_triage_workflow


def _summarize_results(raw_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Collapse pytest-rerunfailures entries per nodeid so flaky tests are flagged clearly."""
    by_node: dict[str, dict[str, Any]] = {}
    for entry in raw_results:
        nid = entry["nodeid"]
        prev = by_node.get(nid)
        if prev is None:
            by_node[nid] = {
                **entry,
                "reruns": 1 if entry["outcome"] == "rerun" else 0,
                "final_outcome": entry["outcome"],
            }
        else:
            prev["reruns"] += 1 if entry["outcome"] == "rerun" else 0
            prev["duration_ms"] = round(prev["duration_ms"] + entry["duration_ms"], 1)
            prev["screenshots"] = sorted(set(prev["screenshots"] + entry["screenshots"]))
            prev["final_outcome"] = entry["outcome"]
            if entry.get("error"):
                prev["error"] = entry["error"]

    final_rows: list[dict[str, Any]] = []
    for row in by_node.values():
        if row["reruns"] > 0 and row["final_outcome"] == "passed":
            row["status"] = "flaky"
        else:
            row["status"] = row["final_outcome"]
        final_rows.append(row)
    return final_rows


def build_html_report(run_data: dict[str, Any], out_path: Path) -> Path:
    """Generate a standalone HTML report with inline screenshot links and summary cards."""
    rows = run_data["summary_rows"]
    total = len(rows)
    passed = sum(1 for r in rows if r["status"] == "passed")
    failed = sum(1 for r in rows if r["status"] == "failed")
    flaky = sum(1 for r in rows if r["status"] == "flaky")

    table_rows = []
    for r in rows:
        shots_html = "".join(
            f'<a href="{html.escape(Path(s).resolve().as_uri())}" target="_blank">'
            f'{html.escape(Path(s).name)}</a><br>'
            for s in r.get("screenshots", [])
        ) or "—"
        err_html = f"<pre>{html.escape(r['error'][-500:])}</pre>" if r.get("error") else "—"
        badge_cls = r["status"]
        table_rows.append(
            f"<tr>"
            f"<td><code>{html.escape(r['name'])}</code></td>"
            f"<td><span class='badge {badge_cls}'>{html.escape(r['status'].upper())}</span></td>"
            f"<td>{r['duration_ms']} ms</td>"
            f"<td>{r['reruns']}</td>"
            f"<td>{shots_html}</td>"
            f"<td>{err_html}</td>"
            f"</tr>"
        )

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>TTACart Playwright Report - {html.escape(run_data['run_id'])}</title>
<style>
  body {{ font-family: Inter, Segoe UI, sans-serif; margin: 28px; background: #f8fafc; color: #0f172a; }}
  .cards {{ display: flex; gap: 16px; margin-bottom: 24px; }}
  .card {{ background: #fff; padding: 14px 20px; border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,.08); min-width: 120px; }}
  .badge {{ padding: 3px 9px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #fff; }}
  .passed {{ background: #16a34a; }} .failed {{ background: #dc2626; }} .flaky {{ background: #d97706; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 10px; overflow: hidden; }}
  th, td {{ padding: 10px 12px; border-bottom: 1px solid #e2e8f0; text-align: left; vertical-align: top; font-size: 13px; }}
  th {{ background: #1e293b; color: #fff; }}
  pre {{ white-space: pre-wrap; max-width: 380px; font-size: 11px; color: #991b1b; }}
</style></head><body>
<h1>Playwright Test Studio Report — {html.escape(run_data['run_id'])}</h1>
<p>Generated: {html.escape(run_data['finished_at'])}</p>
<div class="card" style="margin-bottom: 18px; border-left: 4px solid #2563eb;">
  <b>AI QA Triage Summary</b><br>
  <div style="white-space: pre-wrap; margin-top: 6px; font-size: 13px;">{html.escape(run_data.get('ai_summary', ''))}</div>
</div>
<div class="cards">
  <div class="card"><b>Total</b><br>{total}</div>
  <div class="card"><b>Passed</b><br>{passed}</div>
  <div class="card"><b>Failed</b><br>{failed}</div>
  <div class="card"><b>Flaky (Retried)</b><br>{flaky}</div>
</div>
<table><thead><tr><th>Test</th><th>Status</th><th>Duration</th><th>Retries</th><th>Screenshots</th><th>Error</th></tr></thead>
<tbody>{''.join(table_rows)}</tbody></table>
</body></html>"""
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def run_selected_tests(
    nodeids: list[str],
    headed: bool = True,
    slowmo: int = 200,
    retries: int = 1,
    capture_steps: bool = True,
) -> dict[str, Any]:
    """Run selected pytest node IDs and return structured run summary + HTML report path."""
    if not nodeids:
        raise ValueError("No test cases selected to run.")

    run_id = datetime.now(timezone.utc).strftime("run_%Y%m%d_%H%M%S")
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        *nodeids,
        f"--run-id={run_id}",
        f"--slowmo={slowmo}",
    ]
    if headed:
        cmd.append("--headed")
    if retries > 0:
        cmd.extend(["--reruns", str(retries)])
    if capture_steps:
        cmd.append("--capture-steps")

    proc = subprocess.run(
        cmd,
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )

    run_json = REPORTS_DIR / "runs" / f"{run_id}.json"
    raw = json.loads(run_json.read_text(encoding="utf-8")) if run_json.exists() else {"results": []}
    summary_rows = _summarize_results(raw.get("results", []))
    run_data = {
        "run_id": run_id,
        "finished_at": raw.get("finished_at", datetime.now(timezone.utc).isoformat()),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "summary_rows": summary_rows,
    }
    run_data["ai_summary"] = summarize_test_run(run_data)
    run_data["langgraph_actions"] = run_post_triage_workflow(summary_rows)
    html_path = REPORTS_DIR / f"{run_id}_report.html"
    build_html_report(run_data, html_path)
    run_data["html_report"] = str(html_path)
    run_data["json_report"] = str(run_json)
    return run_data
