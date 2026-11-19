"""Streamlit Web Application for Hello Agent: CSV FAQ Assistant."""
import sys
from pathlib import Path

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd

from src.utils.config import (
    get_openai_api_key,
    get_gemini_api_key,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_GEMINI_MODEL,
    FALLBACK_NOT_FOUND_MESSAGE,
)
from src.tools.data_loader import (
    load_csv_file,
    load_default_datasets,
    get_dataset_summary,
)
from src.agent.faq_agent import create_faq_agent, ask_faq_agent
from src.agent.prompts import SUGGESTED_QUESTIONS

# Page configuration
st.set_page_config(
    page_title="Hello Agent - CSV FAQ Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS styling
st.markdown(
    """
    <style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E3A8A;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        color: #4B5563;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }
    .dataset-badge {
        background-color: #EEF2FF;
        color: #3730A3;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 0.85rem;
        font-weight: 600;
        margin-right: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def initialize_session_state():
    """Set up initial session state attributes."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "active_dfs" not in st.session_state:
        st.session_state.active_dfs = {}


initialize_session_state()

# Check available environment keys
env_openai = get_openai_api_key()
env_gemini = get_gemini_api_key()

# ---------------------------------------------------------
# SIDEBAR: Configuration & Credentials
# ---------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Model & Credentials")

    # If Gemini key is set, prioritize Google Gemini
    provider_options = ["Google Gemini", "OpenAI"] if env_gemini else ["OpenAI", "Google Gemini"]

    provider = st.selectbox(
        "AI Provider:",
        options=provider_options,
        index=0,
        help="Select Google Gemini or OpenAI to power the data reasoning agent.",
    )

    if provider == "Google Gemini":
        custom_key = st.text_input(
            "Gemini API Key (Optional Override)",
            value="",
            type="password",
            placeholder="Loaded securely from .env" if env_gemini else "Enter your Gemini key",
            help="Your .env key is used automatically on the server. Enter a key here only if you wish to override it.",
        )
        api_key_to_use = custom_key.strip() if custom_key and custom_key.strip() else env_gemini

        if env_gemini and not custom_key.strip():
            st.success("Gemini Key loaded securely from .env", icon="🔒")
        elif custom_key.strip():
            st.info("Using session key override", icon="🔑")
        else:
            st.warning("No Gemini key detected in .env or input", icon="⚠️")

        model_choice = st.selectbox(
            "Model:",
            options=["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash"],
            index=0,
            help="gemini-3.1-flash-lite offers high speed and reliability for tabular analysis.",
        )
    else:
        custom_key = st.text_input(
            "OpenAI API Key (Optional Override)",
            value="",
            type="password",
            placeholder="Loaded securely from .env" if env_openai else "Enter your OpenAI key",
            help="Your .env key is used automatically on the server. Enter a key here only if you wish to override it.",
        )
        api_key_to_use = custom_key.strip() if custom_key and custom_key.strip() else env_openai

        if env_openai and not custom_key.strip():
            st.success("OpenAI Key loaded securely from .env", icon="🔒")
        elif custom_key.strip():
            st.info("Using session key override", icon="🔑")
        else:
            st.warning("No OpenAI key detected in .env or input", icon="⚠️")

        model_choice = st.selectbox(
            "Model:",
            options=["gpt-4o-mini", "gpt-4o"],
            index=0,
        )

    st.divider()

    st.header("📂 Data Source Mode")
    datasource_option = st.radio(
        "Select datasets to query:",
        options=[
            "Pre-packaged Datasets (4 Business CSVs)",
            "Upload Custom CSV(s)",
            "Both (Pre-packaged + Custom Uploads)",
        ],
        index=0,
    )

    if st.button("🔄 Clear Chat"):
        st.session_state.messages = []
        st.rerun()

# ---------------------------------------------------------
# MAIN HEADER
# ---------------------------------------------------------
st.markdown('<div class="main-title">🤖 Hello Agent: CSV FAQ Assistant</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">Ask natural language questions across company policy, terms, documentation, and FAQ tables.</div>',
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# LOAD DATASETS
# ---------------------------------------------------------
loaded_dfs: dict[str, pd.DataFrame] = {}

# 1. Load Pre-packaged Datasets
if "Pre-packaged" in datasource_option or "Both" in datasource_option:
    preloaded = load_default_datasets()
    loaded_dfs.update(preloaded)

# 2. Handle Custom File Uploads
if "Upload Custom" in datasource_option or "Both" in datasource_option:
    custom_files = st.file_uploader(
        "Upload one or more CSV files",
        type=["csv"],
        accept_multiple_files=True,
        help="Upload company FAQs, policy documents, or tabular datasets.",
    )
    if custom_files:
        for f in custom_files:
            try:
                df = load_csv_file(f)
                loaded_dfs[f.name] = df
            except Exception as err:
                st.error(f"Error loading {f.name}: {err}")

st.session_state.active_dfs = loaded_dfs

# ---------------------------------------------------------
# DATASET PREVIEWS
# ---------------------------------------------------------
if loaded_dfs:
    with st.expander(
        f"📊 Active Datasets Preview ({len(loaded_dfs)} table{'s' if len(loaded_dfs) > 1 else ''} loaded)",
        expanded=False,
    ):
        tabs = st.tabs(list(loaded_dfs.keys()))
        for tab, (name, df) in zip(tabs, loaded_dfs.items()):
            with tab:
                st.caption(
                    f"**Rows:** {df.shape[0]} | **Columns ({df.shape[1]}):** `{', '.join(df.columns)}`"
                )
                st.dataframe(df.head(5), use_container_width=True)
else:
    st.info("No datasets loaded. Please select pre-packaged datasets or upload a CSV above.")

# ---------------------------------------------------------
# SUGGESTED QUESTIONS
# ---------------------------------------------------------
st.markdown("##### 💡 Suggested Questions")
cols = st.columns(3)
selected_prompt = None
for i, q in enumerate(SUGGESTED_QUESTIONS):
    with cols[i % 3]:
        if st.button(q, key=f"sq_{i}", use_container_width=True):
            selected_prompt = q

# ---------------------------------------------------------
# CHAT INTERACTION & AGENT EXECUTION
# ---------------------------------------------------------
st.divider()

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# User question input
user_query = st.chat_input("Ask a question about the uploaded datasets...")

if selected_prompt:
    user_query = selected_prompt

if user_query:
    if not api_key_to_use:
        st.error(f"Please provide a {provider} API Key in the sidebar or `.env` to continue.")
    elif not loaded_dfs:
        st.error("Please load at least one CSV dataset before asking questions.")
    else:
        st.session_state.messages.append({"role": "user", "content": user_query})
        with st.chat_message("user"):
            st.markdown(user_query)

        with st.chat_message("assistant"):
            with st.spinner(f"Hello Agent ({provider}) is analyzing the tables..."):
                try:
                    df_list = list(loaded_dfs.values())
                    agent = create_faq_agent(
                        dataframes=df_list,
                        api_key=api_key_to_use,
                        provider=provider.lower().replace("google ", ""),
                        model_name=model_choice,
                    )
                    answer = ask_faq_agent(agent, user_query)
                    st.markdown(answer)
                    st.session_state.messages.append({"role": "assistant", "content": answer})
                except Exception as e:
                    err_msg = f"An error occurred while generating the response: {e}"
                    st.error(err_msg)
                    st.session_state.messages.append({"role": "assistant", "content": err_msg})
