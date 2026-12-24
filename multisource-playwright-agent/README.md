# AI-Powered Multi-Source Playwright Test Execution & Reporting Platform (`multisource-playwright-agent`)

An end-to-end QA automation platform combining **Native Playwright Python**, **LangChain Async Parallel Orchestration**, **Groq (`whisper-large-v3-turbo` + `openai/gpt-oss-120b`)**, **Jira Cloud REST v3**, **FastAPI**, **Streamlit**, **SQLite**, and **SMTP Email Delivery (Mailtrap)**.

> 📖 **Project Documentation:**
> - [plan.md](plan.md) — architecture decisions, hardening fixes, and 5-phase build plan
> - [summary_of_the_project.md](summary_of_the_project.md) — complete setup guide, tech stack, community value, and extension roadmap

---

## ✨ Key Capabilities
1. **4 Test Input Sources:**
   - **🎤 Voice Command:** Browser mic recording → Groq Whisper transcription → LangChain + Playwright execution.
   - **✍️ Plain Text:** Natural-language test scenario → LangChain structured plan → Playwright execution.
   - **🧪 Existing Playwright Suite (`15` tests):** `9 pass`, `3 fail`, `3 flaky` executed in parallel via `pytest-xdist`.
   - **🎫 Jira (`TTADEMO` — `10` Bugs, `10` Tasks, `10` Stories):** Multi-select any combination and execute **in parallel** via LangChain async + `async_playwright`.
2. **Headed & Headless Modes:** Live browser execution (with automatic isolated `msedge`/`chrome` fallback if Windows App Control blocks bundled Chromium) and step/failure screenshots.
3. **Consolidated HTML Report + AI Summary + Email Delivery:**
   - Stakeholder-friendly **🤖 AI Consolidated Summary** (with anti-hallucination verification).
   - Standalone HTML report with base64-embedded screenshots, SQLite Run History (`Open Report` HTTP links via `/api/reports/{run_id}`), HTML download, and optional Mailtrap/SMTP email delivery.
   - Built-in collapsible **📖 How to Use This App** quick guide in the Streamlit UI.

## 🛡️ LLM Guardrails & Anti-Hallucination Rules
1. **Strict Scope Guardrail:** Out-of-context queries (non-testing questions) and prompt-injection attempts (`ignore previous instructions`, etc.) are blocked before Playwright runs, returning: *"Out of scope: Please strictly ask questions or give commands related to running Playwright test cases."*
2. **Anti-Hallucination Validators:** `TestExecutionPlan` actions are validated against exact `TTACart` usernames, SKUs, sort options, and page paths (`_validate_plan_grounding`), and AI summaries are verified against executed test IDs (`_is_grounded`).

## 🧪 Stage-by-Stage Verification
```powershell
# Run stage-by-stage unit tests (12 tests across Stages 1-4)
python -m pytest unit_tests/test_stage1_config_jira_voice.py -v
python -m pytest unit_tests/test_stage2_langchain_guardrails.py -v
python -m pytest unit_tests/test_stage3_reporting_email.py -v
python -m pytest unit_tests/test_stage4_api_routes.py -v

# Collect or run the 15 Playwright TTACart tests
python -m pytest tests/ --collect-only -q
```

## 🚀 Quick Start
```powershell
cd multisource-playwright-agent
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium

# Terminal 1: FastAPI Backend (:8000)
python -m uvicorn src.api.main:app --port 8000 --env-file .env

# Terminal 2: Streamlit Frontend (:8501)
python -m streamlit run app.py
```
Open **http://localhost:8501** (API docs: **http://127.0.0.1:8000/docs**).
