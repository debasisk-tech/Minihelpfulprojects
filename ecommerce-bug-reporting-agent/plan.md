# Project Plan & Architecture — AI-Powered E-Commerce Bug Reporting Agent (Myntra Demo)

A complete, phase-by-phase blueprint of how **ecommerce-bug-reporting-agent** was designed, built, tested, and hardened into a portfolio-ready AI engineering project.

> **Disclaimer:** All 300 bug records, root causes, and resolutions in this project are **100% synthetic** and created purely for learning and demonstration. Myntra is used solely as a hypothetical e-commerce case study; this project is not affiliated with Myntra.com and does not depict any real-life Myntra production incidents or data.

---

## 1. Objective & Core Capabilities

Enable Myntra storefront QA engineers, support teams, and developers to report software issues in natural language, automatically check whether the issue already exists in Jira (resolved or unresolved), receive grounded root-cause/resolution recommendations, and safely create new Jira tickets when no match exists.

```mermaid
flowchart LR
    U["User (Streamlit :8501)"] --> API["FastAPI Backend (:8000)"]
    API --> TA["BugTriageAgent"]
    TA --> LLM["Groq LLM<br/>(openai/gpt-oss-120b)"]
    TA --> SS["SemanticBugSearch<br/>(Hybrid + Near-Dup Collapse)"]
    SS --> EMB["EmbeddingService<br/>(all-MiniLM-L6-v2 ONNX)"]
    SS --> CH["ChromaDB<br/>(300+ Indexed Bugs)"]
    API --> JC["JiraIssueCreator<br/>(Preview + Confirm Gate)"]
    JC --> JIRA["Jira Cloud REST API v3<br/>(Project: MYNTRASYN)"]
    JC --> CH
```

---

## 2. Incremental Implementation Plan (Phases 1–6)

### Phase 1 — Project Setup, Dataset Validation & Cleaning
- **Goal:** Establish a clean Python project structure, `.env` secret management, and validate the 300-bug synthetic CSV (`200` Resolved + `100` Unresolved).
- **Deliverables:**
  - `src/utils/config.py` & `.env.example` — typed Jira, dataset, and LLM configuration.
  - `src/data_processing/validate_dataset.py` — 8 automated checks (record counts, duplicate rows/summaries, mandatory fields, allowed statuses, resolved RCA/Resolution completeness, unresolved blank RCA/Resolution, missing values, `YYYY-MM-DD` date formats).
  - `src/data_processing/clean_dataset.py` — disambiguated 75 repeated template summaries into `data/processed/myntra_bugs_300_cleaned.csv` without modifying the raw CSV.
  - `src/data_processing/prepare_jira_import.py` — generated `data/processed/jira_import.csv` plus `docs/jira_field_mapping.md` and `docs/jira_import_instructions.md`.

### Phase 2 — Jira Cloud Integration, Ingestion & Paginated Retrieval
- **Goal:** Connect securely to Jira Cloud REST API v3, provision `MYNTRASYN` + 14 custom fields (`customfield_10237`–`10250`), ingest all 300 bugs idempotently, and build a reusable paginated retriever.
- **Deliverables:**
  - `src/jira/client.py` — thread-safe `JiraClient` (`threading.local()` sessions, `HTTPBasicAuth`, `429`/`5xx` exponential backoff, safe logging without credentials).
  - `src/jira/inspect_jira.py` — read-only CLI to verify connectivity, project metadata, statuses, and custom field IDs.
  - `src/jira/mapper.py` & `src/jira/ingest.py` — ADF formatting (including ADF payloads for `textarea` custom fields), deterministic `csv-bug-<id>` labels, and workflow status transitions (`Resolved → Done`).
  - `src/jira/verify_import.py` — confirmed `300` total (`200` Resolved with RCA/Resolution, `100` Unresolved with blank RCA/Resolution).
  - `src/jira/jira_retriever.py` & `src/jira/jira_field_mapper.py` — paginated `/rest/api/3/search/jql` (`nextPageToken`) retriever and ADF-to-text parser (`docs/jira_retrieval_report.md`).

### Phase 3 — RAG Ingestion Pipeline & Hybrid Semantic Search
- **Goal:** Convert Jira bugs into structured LangChain `Document`s, embed them locally, store them in ChromaDB, and support fast semantic retrieval with status filtering.
- **Deliverables:**
  - `src/rag/document_processor.py` — builds LangChain `Document`s with explicit resolved vs. unresolved separation (unresolved bugs explicitly state no confirmed root cause/fix) + `content_hash` and `updated_date` metadata.
  - `src/rag/embedding_service.py` — `all-MiniLM-L6-v2` (384-dim) with automatic ONNX fallback (`ONNXMiniLM_L6_V2`) for Windows Application Control environments where `torch._C` is blocked.
  - `src/rag/vector_store.py` & `src/rag/ingestion_pipeline.py` — persistent ChromaDB cosine index keyed by `issue_key` (`upsert()` prevents duplicates; incremental sync skips unchanged tickets).
  - `src/rag/semantic_search.py` — hybrid scoring (`0.85 * dense_cosine + 0.15 * keyword_overlap`), status metadata filtering (`all` / `resolved` / `unresolved`), and **Collapse & Group Near-Duplicates** by `(canonical_summary, is_resolved)`.

### Phase 4 — AI-Powered Bug Triaging Engine
- **Goal:** Combine Groq LLM (`openai/gpt-oss-120b`) reasoning with ChromaDB retrieval to classify incoming issues into **Category A (Existing Resolved)**, **Category B (Existing Unresolved)**, or **Category C (New/Unmatched)**.
- **Deliverables:**
  - `src/agent/bug_triage_agent.py` — extracts `functional_area`, `problem_category`, `expected_behavior`, `actual_behavior`, `keywords`, and `possible_severity`; runs balanced `resolved` + `unresolved` search (preventing bucket starvation); logs decisions, `llm_tokens`, and `latency_ms`.
  - `src/agent/issue_classifier.py` — threshold-based classification (`TRIAGE_RESOLVED_THRESHOLD`, `TRIAGE_UNRESOLVED_THRESHOLD`) with multi-ticket references.
  - `src/agent/response_generator.py` — strictly grounds RCA, resolution, and workaround in retrieved Jira fields so the LLM never invents fixes.

### Phase 5 — FastAPI Backend, Streamlit UI & New Jira Ticket Creation
- **Goal:** Expose REST APIs and a colourful Myntra-themed web UI with a safe, human-in-the-loop Jira ticket creation workflow.
- **Deliverables:**
  - `src/api/main.py`, `src/api/routes.py`, `src/api/bug_creation_routes.py` — `/health`, `/api/bugs/search`, `/api/bugs/triage`, `/api/bugs/preview`, `/api/bugs/create`.
  - `src/agent/bug_report_generator.py` & `src/jira/jira_issue_creator.py` — 12-field validation, structured Markdown preview, explicit `confirmed=True` gate, `user-bug-<hash>` duplicate check, `RCA Status = Pending Analysis` (no RCA/Resolution assigned), and real-time auto-indexing into ChromaDB.
  - `app.py` — Streamlit UI (`AI Bug Reporting Assistant`) with sample prompts, collapsed duplicate badges, and review-before-create flow.

### Phase 6 — End-to-End Testing, Architectural Review & Hardening
- **Goal:** Validate all 7 E2E scenarios, conduct a principal-level code review, and apply P0/P1/P2 fixes.
- **Deliverables:**
  - `tests/test_e2e_scenarios.py` & `docs/e2e_test_report.md` — automated E2E coverage for resolved, unresolved, new bug, intermittent, multi-match, Jira-down, and empty-input scenarios (**50 total tests passing**).
  - Hardening applied: HTML/XSS escaping in `app.py`, `CORS_ORIGINS` + optional `BACKEND_API_KEY` middleware, thread-safe `JiraClient`, hybrid search, near-duplicate collapsing, and `.gitignore` coverage for `data/processed/chroma_bugs/`.

---

## 3. Key Architectural Decisions

1. **Ground-Truth Safety Over LLM Creativity:** The LLM is used for structured extraction and explanation, while RCA, resolution steps, and workarounds are copied verbatim from confirmed Jira fields and strictly suppressed on unresolved tickets.
2. **Collapse & Group Near-Duplicates:** Grouping by `(canonical_summary, is_resolved)` keeps the UI clean while preserving the count of sibling tickets as a frequency signal.
3. **Human-in-the-Loop Ticket Creation:** New Jira tickets always pass through `/api/bugs/preview` → explicit user confirmation → `/api/bugs/create` (`confirmed=True`) → real-time ChromaDB upsert.
