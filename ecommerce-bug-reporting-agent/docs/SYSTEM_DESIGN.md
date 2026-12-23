# System Design Document — AI-Powered E-Commerce Bug Reporting Agent

> **Disclaimer:** All 300 bug records, root causes, and resolutions in this project are **100% synthetic** and created strictly for educational and portfolio purposes. **Myntra** is used solely as a hypothetical e-commerce case study; this project is not affiliated with Myntra.com and does not represent real production systems or customer data.

---

## 1. System Overview & Goals

The **AI-Powered E-Commerce Bug Reporting Agent** reduces duplicate Jira tickets and speeds up issue resolution by combining **semantic vector search (ChromaDB + ONNX `all-MiniLM-L6-v2`)**, **LLM structured reasoning (Groq `openai/gpt-oss-120b`)**, and **Jira Cloud REST API v3**.

### Core Design Goals
1. **Zero Hallucinated Fixes:** Separate resolved bugs (`is_resolved=True`) from unresolved bugs (`is_resolved=False`) and copy Root Cause Analysis / Resolution Details strictly from confirmed Jira records.
2. **Human-in-the-Loop Ticket Creation:** Never create a Jira ticket automatically—always validate, preview a structured 12-field report, require explicit user confirmation, and prevent duplicates.
3. **Real-Time Index Synchronization:** Automatically upsert newly created Jira tickets into ChromaDB so subsequent users immediately see them.
4. **Clean Result Diversification:** Collapse near-duplicate Jira tickets by canonical subject while surfacing the collapsed ticket count as a frequency signal.

---

## 2. High-Level System Architecture

![System Architecture](images/system_architecture.jpg)

### Layer Breakdown

| Layer | Technology | Responsibilities | Key Modules |
| :--- | :--- | :--- | :--- |
| **Presentation** | Streamlit (`:8501`) | Capture problem descriptions, render Category A/B/C cards, collapsed-duplicate badges, 12-field new bug form, review preview, and explicit confirmation. | `app.py` |
| **API Gateway** | FastAPI (`:8000`) | Input validation (Pydantic), configurable `CORS_ORIGINS`, optional `X-API-Key` auth, error mapping (`400`/`401`/`422`/`502`), and auto-indexing on creation. | `src/api/main.py`, `routes.py`, `bug_creation_routes.py` |
| **AI & RAG Engine** | Groq (`openai/gpt-oss-120b`), LangChain, ONNX `all-MiniLM-L6-v2`, ChromaDB | Structured problem extraction, balanced resolved/unresolved hybrid search, near-duplicate collapsing, Category A/B/C classification, and grounded explanations. | `src/agent/*`, `src/rag/*` |
| **External System** | Jira Cloud REST API v3 (`MYNTRASYN`) | Paginated JQL retrieval (`nextPageToken`), ADF issue creation, workflow transitions, and duplicate label checks. | `src/jira/*` |

---

## 3. End-to-End Triaging & Creation Workflow

![Triaging and Creation Workflow](images/triaging_and_creation_flow.jpg)

### Step-by-Step Request Lifecycle
1. **User Input (`POST /api/bugs/triage`):** Validates `description` (`min_length=3`). Empty or trivial inputs return `422`.
2. **LLM Extraction (`BugTriageAgent.extract_problem_details`):** Groq extracts `functional_area`, `problem_category`, `expected_behavior`, `actual_behavior`, `keywords`, and `possible_severity` (with deterministic fallback if the LLM is unavailable).
3. **Balanced Hybrid Search (`SemanticBugSearch`):**
   - Queries ChromaDB separately for `scope="resolved"` and `scope="unresolved"` to prevent **bucket starvation**.
   - Scores each candidate using `0.85 * dense_cosine + 0.15 * keyword_overlap`.
   - Collapses near-duplicates by `(canonicalize_summary(summary), is_resolved)` and records sibling keys in `similar_tickets`.
4. **Classification & LLM Relevance Gate (`issue_classifier.py`, `response_generator.py`):**
   - **Category A (`Existing Resolved Bug`):** Best resolved match ≥ `TRIAGE_RESOLVED_THRESHOLD` (`0.40`) and confirmed related by the LLM relevance check (`is_related=True`). Returns confirmed RCA, Resolution Details, and Workaround.
   - **Category B (`Existing Unresolved Bug`):** No resolved match ≥ threshold, and best unresolved match ≥ `TRIAGE_UNRESOLVED_THRESHOLD` (`0.40`) and confirmed related (`is_related=True`). Returns current status and `"under investigation"` notice (`root_cause_analysis=None`, `resolution_details=None`).
   - **Category C (`New or Unmatched Bug`):** No match ≥ threshold, or the LLM flags the top vector hit as unrelated (`is_related=False`). Sets `offer_new_bug_report=True`.
5. **New Bug Creation (`POST /api/bugs/preview` → `POST /api/bugs/create`):**
   - Validates 12 form fields, generates a Markdown preview (`RCA Status: Pending Analysis`), requires `confirmed=True`, checks `user-bug-<hash>` label in Jira to prevent duplicates, creates the Jira `Bug` issue, and upserts the new ticket into ChromaDB.

---

## 4. Data & Vector Storage Design

### Jira Custom Fields (`MYNTRASYN`)
- `customfield_10237`–`10250` store `Affected Area`, `Customer Impact`, `Frequency`, `Reproducibility`, `Steps to Reproduce`, `Expected Result`, `Actual Result`, `Root Cause Analysis`, `Resolution Details`, `Workaround`, `RCA Status`, `Logs / Evidence`, `Business Impact`, and `Test Data / Preconditions` (`textarea` fields use Atlassian Document Format v1).

### ChromaDB Collection (`myntra_jira_bugs`)
- **Distance Metric:** Cosine (`hnsw:space: cosine`), 384-dim unit-normalized `all-MiniLM-L6-v2` vectors.
- **Document ID:** `issue_key` (e.g., `MYNTRASYN-85`) for idempotent `upsert()`.
- **Metadata Stored per Vector:** `issue_key`, `status`, `is_resolved`, `priority`, `component`, `affected_area`, `rca_status`, `created_date`, `updated_date`, `reproducibility`, `frequency`, `content_hash`.
- **Incremental Sync:** `RagIngestionPipeline` compares `(updated_date, content_hash)` against ChromaDB metadata and only embeds/upserts new or modified Jira issues.

---

## 5. Security, Reliability & Observability

- **XSS Protection:** All dynamic Jira fields rendered in Streamlit HTML cards are escaped with `html.escape()`.
- **API Access Control:** Configurable `CORS_ORIGINS` (defaulting to `localhost:8501` / `127.0.0.1:8501`) and optional `BACKEND_API_KEY` (`X-API-Key` header).
- **Credential Hygiene:** `.env` and `data/processed/chroma_bugs/` are gitignored; `JiraClient` logs only HTTP method, path, and status code.
- **Concurrency & Resilience:** `JiraClient` uses `threading.local()` `requests.Session` instances with `429`/`5xx` exponential backoff; `BugTriageAgent` logs `llm_tokens` and `latency_ms` per request.

---

## 6. Verification & Test Strategy

- **51 Automated Tests (`pytest -v`):**
  - Config & placeholder validation (`tests/test_config.py`)
  - CSV schema validation & summary disambiguation (`tests/test_dataset_loader.py`, `test_dataset_validation.py`)
  - Jira REST v3 client, ADF mapper, and paginated retriever (`tests/test_jira_client.py`, `test_jira_mapper.py`, `test_jira_retriever.py`)
  - RAG incremental ingestion & hybrid near-duplicate collapsing (`tests/test_rag_ingestion.py`, `test_semantic_search.py`)
  - Triage Categories A/B/C, 12-field creation gate, API middleware, and 7 E2E scenarios (`tests/test_bug_triage_agent.py`, `test_bug_creation.py`, `test_api.py`, `test_e2e_scenarios.py`).
