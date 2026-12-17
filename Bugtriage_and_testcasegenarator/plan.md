# Implementation Plan: Jira Bug Triage & Test Case Generator

This document outlines the complete engineering plan executed to build the **AI-Powered Jira Bug Triage & Test Case Generator** Proof of Concept (POC).

---

## 1. Project Objective & Scope
Build a self-contained, production-structured POC that demonstrates an end-to-end QA automation workflow:
1. Ingest a synthetic dataset of **200 UI bugs** ([`Data/jira_ui_bugs_200.csv`](Data/jira_ui_bugs_200.csv)) into a Jira Cloud project without leaking pre-filled answers.
2. Allow a QA engineer or developer to enter a **Jira Ticket ID** in a clean web app (or CLI).
3. Fetch live ticket metadata, environment context, and reproduction details via the Jira Cloud REST API v3.
4. Run an **anti-hallucination-grounded LLM pipeline** (Groq or Google Gemini) to produce a triage report, severity/priority recommendations, low-confidence root-cause hypotheses, and categorized QA test cases.
5. Export the results (Markdown / JSON) or optionally post them back to the Jira ticket as a comment.

---

## 2. Architecture & Phased Plan

### Phase 0 — Workspace Structure, Security & Configuration
- **Goal:** Establish a clean, standalone project layout matching repository standards with strict credential isolation.
- **Deliverables:**
  - [`.gitignore`](.gitignore): Ignores `.env`, `.env.*`, `secrets.json`, `credentials.json`, virtual environments, and logs.
  - [`.env.example`](.env.example): Public template with placeholder variables (`JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY`, `LLM_PROVIDER`, `GROQ_API_KEY`, `GROQ_MODEL`, `GEMINI_API_KEY`, `GEMINI_MODEL`).
  - [`src/utils/config.py`](src/utils/config.py): Dataclass-backed configuration loader (`JiraConfig`) with placeholder detection and provider/model helpers (`get_llm_provider`, `get_groq_api_key`, `get_groq_model`, `get_gemini_api_key`, `get_gemini_model`).
  - [`src/tools/dataset_loader.py`](src/tools/dataset_loader.py): Reads `Data/jira_ui_bugs_200.csv` using `utf-8-sig` (handling the UTF-8 BOM) and validates all 25 expected columns.
  - [`requirements.txt`](requirements.txt): Includes Streamlit, Pandas, Requests, `groq`, `google-genai`, `pytest`, and Windows Smart App Control (Python 3.14) compatible dependency pins.

### Phase 1 — Jira Cloud REST API Client & Idempotent Ingestion
- **Goal:** Populate a Jira project with all 200 UI bugs and support reliable ticket retrieval by either Jira key or dataset bug ID.
- **Deliverables:**
  - [`src/jira/client.py`](src/jira/client.py):
    - `JiraClient` with Basic Auth (`email` + API token) and structured error handling (`JiraClientError`).
    - **Atlassian Document Format (ADF)** helpers: `build_adf_description()`, `adf_to_text()`, and `parse_structured_description()` to format rich Jira descriptions and parse fields back out cleanly.
    - `fetch_ticket(ticket_id)`: Queries `GET /rest/api/3/issue/{key}` first; if `404`, falls back to JQL search on the unique `bug-<id>` label so dataset IDs (e.g., `UI-105`) remain resolvable regardless of Jira's auto-assigned sequential key.
    - `search_jql_all()`: Paginated `/rest/api/3/search/jql` helper using `nextPageToken`.
    - `add_comment()`: Optional helper to post formatted ADF comments onto an existing ticket.
  - [`src/jira/ingest.py`](src/jira/ingest.py):
    - Maps CSV priorities (`P1`/`P2`/`P3` + `Critical`) into standard Jira Cloud priorities (`Highest`, `High`, `Medium`, `Low`).
    - Normalizes comma-separated labels (removing whitespace) and appends `bug-<id>` for idempotency.
    - **Zero Ground-Truth Leakage:** Intentionally leaves `Root Cause`, `Resolution`, and `Test Cases` headings empty in every ingested Jira ticket so the AI performs genuine triage and users can populate those sections afterward.
    - Supports `--dry-run`, `--limit`, `--start`, `--project`, and `--skip-existing`.

### Phase 2 — Anti-Hallucination Specification & Grounded Prompting
- **Goal:** Prevent the LLM from inventing UI controls, APIs, error codes, file paths, or unsupported behaviors.
- **Deliverables:**
  - [`Anti-HallucinationRule.md`](Anti-HallucinationRule.md): Single-source-of-truth specification defining:
    - Strict Jira-ticket-only scope of knowledge.
    - Mandatory `"Insufficient information to determine."` fallback for missing/unclear fields.
    - Explicit `"Inference (low confidence)"` tagging + DevTools/UI verification steps for root-cause hypotheses.
    - Ticket-grounded test case variations across 5 categories (**Positive**, **Negative**, **Boundary**, **Exploratory**, **Regression**).
    - 4-step audit process (**Verified Facts**, **Missing / Unknown Information**, **Generated Output**, **Self-Validation Check**).
  - [`src/agent/prompts.py`](src/agent/prompts.py): Loads `Anti-HallucinationRule.md` directly at runtime (`load_anti_hallucination_rules()`) and combines it with a strict JSON output schema (`build_system_prompt()`, `build_ticket_user_prompt()`).

### Phase 3 — Multi-Provider AI Triage & Test Case Generator
- **Goal:** Execute deterministic (`temperature = 0.0`) bug analysis and validate outputs against a strict schema.
- **Deliverables:**
  - [`src/agent/triage_agent.py`](src/agent/triage_agent.py):
    - Pydantic models (`TriageResult`, `TicketSummaryOutput`, `TriageReportOutput`, `SeverityRecommendation`, `PriorityRecommendation`, `RootCauseHypothesis`, `GeneratedTestCase`, `SelfValidationCheck`).
    - Dual-provider support: **Groq** (`openai/gpt-oss-120b` with JSON mode and configurable `reasoning_effort`) and **Google Gemini** (`gemini-3.1-flash-lite` via `google-genai` JSON MIME mode).
    - Resilient `extract_json_object()` parser and `format_triage_markdown()` report exporter.

### Phase 4 — Web UI & CLI Entry Points
- **Goal:** Provide a clean, user-friendly interface focused strictly on ticket lookup, triage insights, and test case output.
- **Deliverables:**
  - [`src/app.py`](src/app.py): Streamlit UI featuring:
    - Hero header, quick-sample ticket pills, Ticket ID input, and optional QA context notes.
    - Live step progress (`st.status`) for Jira fetch + AI processing.
    - Fetched Jira Ticket card + 5-metric KPI strip.
    - 4 organized tabs: **Triage & Root Cause**, **Test Cases** (with category filters), **Anti-Hallucination Audit**, and **Export & Jira** (Markdown/JSON download + optional Jira comment write-back).
    - Configuration and raw rule documents remain hidden in the backend/environment rather than cluttering the user UI.
  - [`src/main.py`](src/main.py): Launcher for Streamlit UI or terminal CLI (`--cli`, `--ticket <ID>`, `--provider <groq|gemini>`).

### Phase 5 — Automated Testing & Verification
- **Goal:** Verify every module offline with unit tests and confirm end-to-end behavior.
- **Deliverables:**
  - [`tests/test_config.py`](tests/test_config.py): Config loading, placeholder detection, provider/model overrides.
  - [`tests/test_dataset.py`](tests/test_dataset.py): 200-row dataset & 25-column schema checks.
  - [`tests/test_jira_client.py`](tests/test_jira_client.py): ADF round-trip, direct & fallback ticket lookup, pagination, comments.
  - [`tests/test_ingest.py`](tests/test_ingest.py): Label normalization, priority mapping, empty ground-truth headings, dry-run, duplicate skipping.
  - [`tests/test_prompts.py`](tests/test_prompts.py): Anti-hallucination rule loading and sanitized ticket prompt serialization.
  - [`tests/test_triage_agent.py`](tests/test_triage_agent.py): JSON extraction, schema validation, Groq & Gemini mock flows.

---

## 3. Future Extension Roadmap
1. **Evaluation Benchmark:** Score LLM severity/priority/root-cause/test-case quality against the held-out columns in `Data/jira_ui_bugs_200.csv`.
2. **Automation Script Export:** Convert generated test cases into Playwright or Selenium starter scripts.
3. **Duplicate Ticket Detection:** Compare incoming bugs against existing Jira tickets using semantic similarity.
4. **PRD / Design-Spec RAG:** Attach product specs so root-cause and expected-behavior checks can cross-reference verified documentation.
