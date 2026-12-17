"""Entry point for Bugtriage_and_testcasegenarator (Streamlit UI or CLI)."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

# Ensure project root is in sys.path so 'src' can always be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.agent.triage_agent import format_triage_markdown, triage_and_generate_test_cases
from src.jira.client import JiraClient
from src.tools.dataset_loader import load_bug_dataset
from src.utils.config import (
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_jira_config,
    get_llm_provider,
)


def run_cli(ticket_id: str | None = None, provider: str | None = None) -> None:
    """Run CLI environment check or triage a single Jira ticket by ID."""
    if not ticket_id:
        df = load_bug_dataset()
        jira_cfg = get_jira_config()
        print("Bug Triage & Test Case Generator (CLI)")
        print(f" - Dataset rows loaded: {len(df)}")
        print(f" - Jira configured: {jira_cfg.is_configured}")
        print(f" - Default LLM provider: {get_llm_provider()}")
        print(f" - Groq configured: {bool(get_groq_api_key())} (model: {get_groq_model()})")
        print(f" - Gemini configured: {bool(get_gemini_api_key())} (model: {get_gemini_model()})")
        print("Tip: pass --ticket UI-1 to triage a Jira ticket from the CLI.")
        return

    client = JiraClient()
    ticket = client.fetch_ticket(ticket_id)
    result = triage_and_generate_test_cases(ticket, provider=provider)
    print(format_triage_markdown(ticket, result))


def main() -> None:
    parser = argparse.ArgumentParser(description="Jira Bug Triage & Test Case Generator")
    parser.add_argument("--cli", action="store_true", help="Run in CLI mode instead of Streamlit UI.")
    parser.add_argument("--ticket", type=str, default=None, help="Ticket ID to triage in CLI mode (e.g. UI-1).")
    parser.add_argument("--provider", type=str, choices=["groq", "gemini"], default=None, help="LLM provider override.")
    args = parser.parse_args()

    if args.cli or args.ticket:
        run_cli(ticket_id=args.ticket, provider=args.provider)
    else:
        app_path = Path(__file__).parent / "app.py"
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)], check=False)


if __name__ == "__main__":
    main()
