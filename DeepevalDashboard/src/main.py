"""Entry point for DeepevalDashboard (Streamlit UI or CLI)."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

# Ensure project root is in sys.path so 'src' can always be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.config import (
    DATA_DIR,
    get_confident_api_key,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_llm_provider,
    get_openai_api_key,
    get_openai_model,
)


def run_cli() -> None:
    """Print environment and scaffold status."""
    print("DeepEval Dashboard (CLI)")
    print(f" - Project root: {PROJECT_ROOT}")
    print(f" - Data directory: {DATA_DIR} (exists: {DATA_DIR.exists()})")
    print(f" - Default LLM provider: {get_llm_provider()}")
    print(f" - OpenAI configured: {bool(get_openai_api_key())} (model: {get_openai_model()})")
    print(f" - Gemini configured: {bool(get_gemini_api_key())} (model: {get_gemini_model()})")
    print(f" - Groq configured: {bool(get_groq_api_key())} (model: {get_groq_model()})")
    print(f" - Confident AI configured: {bool(get_confident_api_key())}")


def main() -> None:
    parser = argparse.ArgumentParser(description="DeepEval Dashboard")
    parser.add_argument("--cli", action="store_true", help="Run environment status check in CLI mode.")
    args = parser.parse_args()

    if args.cli:
        run_cli()
    else:
        app_path = Path(__file__).parent / "app.py"
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path)], check=False)


if __name__ == "__main__":
    main()
