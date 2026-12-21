"""Starter Streamlit UI for DeepevalDashboard."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.config import (
    get_confident_api_key,
    get_gemini_api_key,
    get_gemini_model,
    get_groq_api_key,
    get_groq_model,
    get_llm_provider,
    get_openai_api_key,
    get_openai_model,
)


def main() -> None:
    st.set_page_config(page_title="DeepEval Dashboard", page_icon="📊", layout="wide")
    st.title("DeepEval Dashboard")
    st.caption("Project scaffold ready — add evaluation datasets, metrics, and visualizations here.")

    st.subheader("Environment Status")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Default Provider", get_llm_provider())
    col2.metric("OpenAI Key", "Configured" if get_openai_api_key() else "Missing", help=get_openai_model())
    col3.metric("Gemini Key", "Configured" if get_gemini_api_key() else "Missing", help=get_gemini_model())
    col4.metric("Groq Key", "Configured" if get_groq_api_key() else "Missing", help=get_groq_model())

    st.info(
        f"Confident AI key: {'Configured' if get_confident_api_key() else 'Not configured (optional)'}. "
        "Copy `.env.example` to `.env` to configure credentials."
    )


if __name__ == "__main__":
    main()
