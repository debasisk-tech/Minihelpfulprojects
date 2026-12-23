"""Entry point for ecommerce-bug-reporting-agent (CLI status & Milestone 1 runner)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.config import (
    DATA_DIR,
    get_dataset_path,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_jira_config,
    get_llm_provider,
)


def run_cli() -> None:
    """Print environment, Jira, and dataset readiness."""
    jira_cfg = get_jira_config()
    ds_path = get_dataset_path()
    print("AI-Powered E-commerce Bug Reporting Agent (Myntra) — Milestone 1")
    print(f" - Project root: {PROJECT_ROOT}")
    print(f" - Data directory: {DATA_DIR} (exists: {DATA_DIR.exists()})")
    print(f" - Dataset CSV: {ds_path} (exists: {ds_path.exists()})")
    print(f" - Jira configured: {jira_cfg.is_configured} (project: {jira_cfg.project_key})")
    print(f" - Jira custom fields mapped: {list(jira_cfg.custom_fields.keys()) or 'none (using ADF fallback)'}")
    print(f" - Default LLM provider: {get_llm_provider()}")
    print(f" - Groq configured: {bool(get_groq_api_key())} (model: {get_groq_model()})")
    print(f" - Gemini configured: {bool(get_gemini_api_key())} (model: {get_gemini_model()})")


def main() -> None:
    parser = argparse.ArgumentParser(description="E-Commerce Bug Reporting Agent")
    parser.add_argument("--cli", action="store_true", help="Print environment & Jira readiness.")
    args = parser.parse_args()
    run_cli() if args.cli else run_cli()


if __name__ == "__main__":
    main()
