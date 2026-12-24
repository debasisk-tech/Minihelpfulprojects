"""Stage 3 Tests: Consolidated HTML Report, SQLite History, and Mailtrap/SMTP Email Delivery."""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.executor.playwright_runner import ExecutionItemResult
from src.reporting.email_sender import send_report_email
from src.reporting.report_builder import build_consolidated_html_report, list_run_history
from src.utils.config import SmtpConfig


def test_stage3_html_report_embeds_screenshots_and_saves_sqlite(tmp_path: Path):
    shot = tmp_path / "step1.png"
    shot.write_bytes(b"\x89PNG\r\n\x1a\n")
    results = [
        ExecutionItemResult(
            item_id="TTADEMO-19",
            source_type="jira_task",
            title="Verify 8% tax",
            status="passed",
            duration_ms=512.3,
            screenshots=[str(shot)],
            logs=["OK: assert_tax_math"],
        )
    ]
    with patch("src.reporting.report_builder.REPORTS_DIR", tmp_path), patch("src.reporting.report_builder.HISTORY_DB_PATH", tmp_path / "h.db"):
        html_file = build_consolidated_html_report("run_stage3", "jira_task", False, results)
        assert html_file.exists()
        assert "data:image/png;base64," in html_file.read_text(encoding="utf-8")
        hist = list_run_history(db_path=tmp_path / "h.db")
        assert len(hist) == 1 and hist[0]["passed"] == 1


def test_stage3_email_sender_validates_and_sends_via_smtp(tmp_path: Path):
    html_file = tmp_path / "rep.html"
    html_file.write_text("<html><body>Report</body></html>", encoding="utf-8")
    cfg = SmtpConfig(host="sandbox.smtp.mailtrap.io", port=2525, user="u", password="p", sender="qa@example.com")

    with pytest.raises(ValueError, match="valid recipient"):
        send_report_email("not-an-email", "run_1", html_file, "ok", smtp_config=cfg)

    with patch("src.reporting.email_sender.smtplib.SMTP") as mock_smtp:
        out = send_report_email("qa-team@example.com", "run_1", html_file, "1/1 passed", smtp_config=cfg)
    assert out["status"] == "sent"
    mock_smtp.return_value.__enter__.return_value.send_message.assert_called_once()


def test_stage3_ai_summarizer_rejects_hallucinated_test_id():
    from types import SimpleNamespace
    from unittest.mock import MagicMock
    from src.reporting.ai_summarizer import generate_consolidated_summary

    res = [
        ExecutionItemResult(
            item_id="TTADEMO-19",
            source_type="jira_task",
            title="Verify 8% tax",
            status="passed",
            duration_ms=500.0,
        )
    ]
    mock_groq = MagicMock()
    mock_groq.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="TTADEMO-999 failed due to crash."))]
    )
    summary = generate_consolidated_summary(res, "jira_task", groq_client=mock_groq)
    assert "TTADEMO-999" not in summary
    assert "1 passed" in summary
