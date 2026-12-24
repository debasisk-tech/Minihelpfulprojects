"""SMTP email delivery for consolidated Playwright HTML reports (Mailtrap / standard SMTP)."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from src.utils.config import SmtpConfig, get_smtp_config


def send_report_email(
    recipient_email: str,
    run_id: str,
    html_report_path: Path,
    summary_text: str,
    smtp_config: SmtpConfig | None = None,
) -> dict[str, str]:
    """Send the consolidated HTML report both as HTML body and attachment."""
    recipient = recipient_email.strip()
    if not recipient or "@" not in recipient:
        raise ValueError("Please enter a valid recipient email address.")

    cfg = smtp_config or get_smtp_config()
    if not cfg.is_configured:
        raise ValueError("SMTP settings are not configured in .env (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS).")

    if not html_report_path.exists():
        raise FileNotFoundError(f"HTML report not found: {html_report_path}")

    html_content = html_report_path.read_text(encoding="utf-8")
    msg = EmailMessage()
    msg["Subject"] = f"[Playwright QA Report] {run_id} — {summary_text}"
    msg["From"] = cfg.sender
    msg["To"] = recipient
    msg.set_content(f"Playwright Execution Summary ({run_id}):\n{summary_text}\n\nSee attached HTML report.")
    msg.add_alternative(html_content, subtype="html")
    msg.add_attachment(
        html_content.encode("utf-8"),
        maintype="text",
        subtype="html",
        filename=html_report_path.name,
    )

    with smtplib.SMTP(cfg.host, cfg.port, timeout=20) as server:
        server.starttls()
        server.login(cfg.user, cfg.password)
        server.send_message(msg)

    return {"status": "sent", "recipient": recipient, "run_id": run_id}
