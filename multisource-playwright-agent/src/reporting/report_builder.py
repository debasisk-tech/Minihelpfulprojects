"""SQLite run history + consolidated standalone HTML report generator."""
from __future__ import annotations

import base64
import html
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.executor.playwright_runner import ExecutionItemResult
from src.reporting.ai_summarizer import generate_consolidated_summary
from src.utils.config import HISTORY_DB_PATH, REPORTS_DIR


def _init_db(db_path: Path | None = None) -> Path:
    resolved = db_path or HISTORY_DB_PATH
    resolved.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(resolved) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS run_history (
                run_id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                source_mode TEXT NOT NULL,
                headed INTEGER NOT NULL,
                total INTEGER NOT NULL,
                passed INTEGER NOT NULL,
                failed INTEGER NOT NULL,
                flaky INTEGER NOT NULL,
                html_report TEXT NOT NULL,
                results_json TEXT NOT NULL
            )
            """
        )
    return resolved


def save_run_history(
    run_id: str,
    source_mode: str,
    headed: bool,
    results: list[ExecutionItemResult],
    html_report_path: Path,
    db_path: Path | None = None,
) -> None:
    resolved = _init_db(db_path)
    total = len(results)
    passed = sum(1 for r in results if r.status == "passed")
    failed = sum(1 for r in results if r.status == "failed")
    flaky = sum(1 for r in results if r.status == "flaky")
    with sqlite3.connect(resolved) as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO run_history
            (run_id, created_at, source_mode, headed, total, passed, failed, flaky, html_report, results_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                datetime.now(timezone.utc).isoformat(),
                source_mode,
                1 if headed else 0,
                total,
                passed,
                failed,
                flaky,
                str(html_report_path),
                json.dumps([r.model_dump() for r in results]),
            ),
        )


def list_run_history(limit: int = 20, db_path: Path | None = None) -> list[dict[str, Any]]:
    resolved = _init_db(db_path)
    with sqlite3.connect(resolved) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT run_id, created_at, source_mode, headed, total, passed, failed, flaky, html_report "
            "FROM run_history ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def _img_tag(path_str: str) -> str:
    p = Path(path_str)
    if not p.exists():
        return ""
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return (
        f'<div style="margin:6px 0;">'
        f'<div style="font-size:11px;color:#475569;">{html.escape(p.name)}</div>'
        f'<img src="data:image/png;base64,{b64}" style="max-width:320px;border:1px solid #cbd5e1;border-radius:6px;" />'
        f"</div>"
    )


def build_consolidated_html_report(
    run_id: str,
    source_mode: str,
    headed: bool,
    results: list[ExecutionItemResult],
    ai_summary: str | None = None,
) -> Path:
    """Create a self-contained HTML report with AI summary and embedded base64 screenshots."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = REPORTS_DIR / f"{run_id}_report.html"
    summary_text = ai_summary if ai_summary is not None else generate_consolidated_summary(results, source_mode)

    total = len(results)
    passed = sum(1 for r in results if r.status == "passed")
    failed = sum(1 for r in results if r.status == "failed")
    flaky = sum(1 for r in results if r.status == "flaky")

    rows_html = []
    for r in results:
        shots = "".join(_img_tag(s) for s in r.screenshots[:4]) or "—"
        logs_html = "<br>".join(html.escape(l) for l in r.logs[-6:]) or "—"
        err_html = f"<pre>{html.escape(r.error[-600:])}</pre>" if r.error else "—"
        rows_html.append(
            f"<tr>"
            f"<td><b>{html.escape(r.item_id)}</b><br><span style='color:#64748b;font-size:12px;'>{html.escape(r.title)}</span></td>"
            f"<td><code>{html.escape(r.source_type)}</code></td>"
            f"<td><span class='badge {r.status}'>{html.escape(r.status.upper())}</span></td>"
            f"<td>{r.duration_ms} ms</td>"
            f"<td>{shots}</td>"
            f"<td><div style='font-size:11px;'>{logs_html}</div>{err_html}</td>"
            f"</tr>"
        )

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Multi-Source Playwright Report - {html.escape(run_id)}</title>
<style>
  body {{ font-family: Inter, Segoe UI, sans-serif; margin: 28px; background: #f8fafc; color: #0f172a; }}
  .cards {{ display: flex; gap: 14px; margin: 18px 0 22px; flex-wrap: wrap; }}
  .card {{ background: #fff; padding: 14px 20px; border-radius: 10px; box-shadow: 0 1px 4px rgba(0,0,0,.08); min-width: 120px; }}
  .badge {{ padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #fff; }}
  .passed {{ background: #16a34a; }} .failed {{ background: #dc2626; }} .flaky {{ background: #d97706; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 10px; overflow: hidden; }}
  th, td {{ padding: 10px 12px; border-bottom: 1px solid #e2e8f0; text-align: left; vertical-align: top; font-size: 13px; }}
  th {{ background: #0f172a; color: #fff; }}
  pre {{ white-space: pre-wrap; max-width: 380px; font-size: 11px; color: #991b1b; }}
</style></head><body>
<h1>AI-Powered Multi-Source Playwright Execution Report</h1>
<p><b>Run ID:</b> {html.escape(run_id)} &nbsp;|&nbsp; <b>Source:</b> {html.escape(source_mode)} &nbsp;|&nbsp; <b>Mode:</b> {'Headed' if headed else 'Headless'}</p>
<div class="card" style="margin: 14px 0; border-left: 4px solid #2563eb;">
  <b>🤖 AI Executive Summary</b><br>
  <div style="margin-top:6px;line-height:1.5;color:#1e293b;">{html.escape(summary_text)}</div>
</div>
<div class="cards">
  <div class="card"><b>Total</b><br>{total}</div>
  <div class="card"><b>Passed</b><br>{passed}</div>
  <div class="card"><b>Failed</b><br>{failed}</div>
  <div class="card"><b>Flaky</b><br>{flaky}</div>
</div>
<table><thead><tr><th>Scenario</th><th>Source</th><th>Status</th><th>Duration</th><th>Screenshots</th><th>Logs &amp; Errors</th></tr></thead>
<tbody>{''.join(rows_html)}</tbody></table>
</body></html>"""
    out_path.write_text(doc, encoding="utf-8")
    save_run_history(run_id, source_mode, headed, results, out_path)
    return out_path
