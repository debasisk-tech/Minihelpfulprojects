# Project Plan — AI-Powered Multi-Source Playwright Test Execution & Reporting Platform

This document details how **`multisource-playwright-agent`** was planned, architected, and built incrementally against the **TTACart** demo e-commerce application (`https://app.thetestingacademy.com/playwright/ttacart/`).

---

## 1. Architecture & Core Design Decisions
1. **Native Playwright Python (No MCP):** Uses Playwright Python's `sync_api` and `async_api` directly for deterministic browser execution, while **LangChain (`langchain-groq`)** handles comprehension and parallel orchestration.
2. **FastAPI + Streamlit Stack:** Chosen for 100% Python consistency, native browser microphone recording (`st.audio_input`), zero `node_modules/` overhead, and built-in report/history widgets.
3. **4 Input Sources:**
   - **Voice Command** (`whisper-large-v3-turbo` via Groq)
   - **Plain Text Scenario** (`openai/gpt-oss-120b` via LangChain structured output)
   - **Existing 15 Playwright Tests** (`9 pass`, `3 fail`, `3 flaky`, parallelized via `pytest-xdist`)
   - **Jira (`TTADEMO` — 10 Bugs, 10 Tasks, 10 Stories)** executed concurrently via LangChain `asyncio.gather` + `async_playwright`
4. **Strict Guardrails & Anti-Hallucination:**
   - Out-of-scope & prompt-injection requests are blocked with HTTP `400` (*"Out of scope: Please strictly ask questions or give commands related to running Playwright test cases."*).
   - Post-LLM validator (`_validate_plan_grounding`) rejects invented usernames, SKUs, sort keys, or external URLs.
   - AI Consolidated Summaries (`ai_summarizer.py`) verify no non-existent `test_*` or `TTADEMO-*` IDs are cited.
5. **Windows & Parallelism Hardening:**
   - **Browser Probe Fallback:** `_launch_browser` and `conftest.py` probe `new_page()` so Windows renderer crashes (`Target crashed` / `0x11C7`) automatically fall back from bundled Chromium to isolated `msedge` / `chrome` contexts.
   - **`pytest-xdist` Worker Merge:** Each worker writes `<run_id>__<worker_id>.json` and `run_existing_pytest_suite()` merges all worker files so parallel runs never drop results.
   - **Clickable Report Links:** FastAPI serves `GET /api/reports/{run_id}` so Streamlit's SQLite Run History displays `Open Report` links instead of local file paths.

---

## 2. Phase-by-Phase Implementation

| Phase | Scope | Key Deliverables |
| :---: | :--- | :--- |
| **Phase 1** | **Lightweight 15-Test Playwright Framework** | `pages/ttacart_pages.py`, `tests/conftest.py`, `test_ttacart_pass.py` (9), `test_ttacart_fail.py` (3), `test_ttacart_flaky.py` (3). |
| **Phase 2** | **30 Jira Demo Items & Ingestion** | `data/jira_seed_30.csv` (10 Bugs, 10 Tasks, 10 Stories) + idempotent `src/jira/ingest_demo_data.py` (`TTADEMO`). |
| **Phase 3** | **Multi-Source + LangChain Async + Guardrails** | `voice_transcriber.py`, `jira_fetcher.py`, `langchain_planner.py`, `playwright_runner.py`. |
| **Phase 4** | **HTML Reporting, SQLite, AI Summary & Email** | `report_builder.py` (base64 screenshots + SQLite), `ai_summarizer.py`, `email_sender.py` (Mailtrap/SMTP). |
| **Phase 5** | **FastAPI + Streamlit UI + Stage Tests** | `src/api/main.py` & `routes.py`, `app.py` (4 tabs, History, How-to-Use guide), and `unit_tests/test_stage1..4`. |
