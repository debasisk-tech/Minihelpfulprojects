# Project Summary: AI-Powered Jira Bug Triage & Test Case Generator 🐞🧪

A comprehensive overview of the business use case, architecture, engineering decisions, anti-hallucination design, and future QA Proof of Concept (POC) potential for **Bugtriage_and_testcasegenarator**.

---

## 1. Executive Summary & QA Use Case

### The Problem
In fast-moving software and QA teams, bug tickets logged in issue trackers like Jira often vary widely in completeness and clarity. QA engineers, triage leads, and developers spend significant manual effort on every ticket:
1. Reading scattered metadata, browser/OS details, and reproduction steps.
2. Assessing whether the bug is reproducible and whether its **Severity** and **Priority** match its actual user impact.
3. Formulating initial **root-cause hypotheses** and deciding what to inspect first.
4. Authoring comprehensive **test cases** (Positive, Negative, Boundary, Exploratory, and Regression) from scratch before and after a fix.

### The Solution (This POC)
**Bugtriage_and_testcasegenarator** demonstrates an automated, human-in-the-loop **Jira Bug Assistant**:
- A curated test dataset of **200 UI bugs** ([`Data/jira_ui_bugs_200.csv`](Data/jira_ui_bugs_200.csv)) is ingested into a Jira Cloud project with answer fields (`Root Cause`, `Resolution`, `Test Cases`) intentionally left blank.
- Entering any **Jira Ticket ID** in the web application fetches the live ticket directly from Jira.
- An LLM pipeline (powered by **Groq** or **Google Gemini** at `temperature = 0.0`) performs **strictly grounded bug triage** and **test case generation** under explicit anti-hallucination rules.
- The app displays structured triage findings, categorized test cases, and a transparent verification audit—with one-click Markdown/JSON export and optional comment posting back to Jira.

---

## 2. How This Serves as a QA POC for Future Projects

This project is designed as a modular blueprint that QA teams can adapt for real-world workflows:

| POC Capability | Current Implementation | Future Production Adaptation |
| :--- | :--- | :--- |
| **Issue Tracker Integration** | Jira Cloud REST API v3 (`src/jira/client.py`) | Swap or extend to Azure DevOps, Linear, GitHub Issues, or Jira Server/Data Center |
| **Dataset / Ticket Seeding** | Idempotent 200-bug CSV ingester (`src/jira/ingest.py`) | Replay anonymized production incidents to benchmark new prompts or models |
| **Grounded AI Triage** | Ticket-only scope enforced via `Anti-HallucinationRule.md` | Ground against internal PRDs, OpenAPI specs, or component catalogs via RAG |
| **Test Case Authoring** | 5 QA categories (Positive, Negative, Boundary, Exploratory, Regression) | Export directly to TestRail / Zephyr / Xray CSV or Playwright/Selenium skeletons |
| **Auditability** | Separate `Verified Facts`, `Missing Information`, & `Self-Validation Check` | Track triage quality metrics and gate automated Jira updates behind human approval |

---

## 3. System Architecture & End-to-End Dataflow

```mermaid
flowchart TD
    subgraph DataSeed ["Offline Seeding (One-Time / Idempotent)"]
        CSV["Data/jira_ui_bugs_200.csv<br/>(200 UI Bug Records)"]
        Ingest["src/jira/ingest.py<br/>(Omits Root Cause, Resolution & Test Cases)"]
        CSV --> Ingest
    end

    subgraph Jira ["Jira Cloud Instance"]
        JiraAPI["Jira REST API v3<br/>(Projects, Issues, JQL Search, Comments)"]
    end

    subgraph App ["Streamlit Web App & CLI"]
        User(["QA Engineer / Developer"])
        UI["src/app.py / src/main.py<br/>(Ticket ID Lookup + Results Tabs)"]
        Config["src/utils/config.py<br/>(Local .env Credentials & Provider Settings)"]
    end

    subgraph AI ["Grounded Triage & Test Case Pipeline"]
        JiraClient["src/jira/client.py<br/>(Fetch & Normalize ADF Ticket)"]
        Rules["Anti-HallucinationRule.md<br/>(Verification & Grounding Spec)"]
        Prompts["src/agent/prompts.py<br/>(System Rules + Sanitized Ticket JSON)"]
        Agent["src/agent/triage_agent.py<br/>(Groq / Gemini + Pydantic Validation)"]
    end

    Ingest -->|Create Issues in Jira| JiraAPI
    User -->|Enters Ticket ID| UI
    UI -->|Fetch Ticket| JiraClient
    JiraClient <-->|GET /issue or JQL Fallback| JiraAPI
    Config -->|API Keys & Model Config| Agent
    JiraClient -->|Normalized Ticket Dict| Prompts
    Rules -->|Loaded at Runtime| Prompts
    Prompts -->|Deterministic Prompt| Agent
    Agent -->|Validated TriageResult| UI
    UI -->|Optional Comment Write-Back| JiraClient
```

---

## 4. Key Engineering Decisions & Challenges Solved

### 1. Zero Ground-Truth Leakage During Benchmarking
The source dataset (`jira_ui_bugs_200.csv`) includes pre-written `root_cause`, `resolution`, and `test_cases` columns. To ensure a realistic POC where the AI genuinely reasons from symptoms alone, the ingestion script strips those values and leaves empty `Root Cause`, `Resolution`, and `Test Cases` headings in Jira. Those held-out CSV columns remain available offline if you want to evaluate AI accuracy later.

### 2. Jira Cloud REST API v3 Compatibility
- **Atlassian Document Format (ADF):** Jira REST v3 requires ADF JSON instead of plain strings. [`src/jira/client.py`](src/jira/client.py) builds clean ADF sections on ingestion and flattens ADF trees back into structured key-value metadata and sections on retrieval.
- **Priority & Label Normalization:** Dataset priorities (`P1`/`P2`/`P3` + `Critical`) map cleanly to Jira Cloud priorities (`Highest`, `High`, `Medium`, `Low`), and comma-separated labels are sanitized to remove spaces while tagging each issue with `bug-<id>`.
- **Dual Lookup (`fetch_ticket`):** Supports looking up by Jira's auto-assigned issue key (e.g., `UI-1`) as well as falling back to JQL label search when a user enters the original dataset ID (e.g., `UI-105`).
- **Paginated JQL Search:** Handles Jira Cloud's `/rest/api/3/search/jql` `nextPageToken` pagination and minimal default field behavior cleanly.

### 3. Anti-Hallucination Design (`Anti-HallucinationRule.md`)
LLM outputs for QA are only useful if engineers can trust them. The project embeds [`Anti-HallucinationRule.md`](Anti-HallucinationRule.md) directly into the runtime system prompt:
- **Ticket-Only Knowledge Scope:** Prohibits fabricating UI buttons, API endpoints, file paths, CSS classes, or error codes.
- **Explicit Uncertainty:** Missing fields are flagged as `"Insufficient information to determine."`, and every root-cause candidate must be labeled `"Inference (low confidence)"` with concrete browser/DevTools verification steps.
- **4-Step Self-Audit:** Every response includes `Verified Facts`, `Missing / Unknown Information`, the `Generated Output`, and a `Self-Validation Check` validated against Pydantic schemas in [`src/agent/triage_agent.py`](src/agent/triage_agent.py).

### 4. Multi-Provider Flexibility (Groq & Google Gemini)
- Configured via `.env` (`LLM_PROVIDER=groq` or `gemini`), supporting high-speed reasoning with **Groq** (`openai/gpt-oss-120b`) as well as **Google Gemini** (`gemini-3.1-flash-lite`) at `temperature = 0.0`.
- Uses structured JSON mode + regex/Pydantic extraction to ensure consistent UI rendering without brittle parsing failures.

### 5. Security & Cost-Conscious Setup
- **Zero Secrets in Git or Docs:** All Jira domains, emails, API tokens, and LLM keys reside exclusively in the gitignored `.env` file. Public templates (`.env.example`) and documentation contain only generic placeholders.
- **Idempotent Ingestion & Dry-Run Mode:** `src/jira/ingest.py --dry-run` validates all 200 payloads locally with zero API calls, and live runs skip already-ingested `bug-*` tags to avoid duplicate tickets or wasted API requests.

---

## 5. Tech Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Language** | Python 3.14 | Core application runtime |
| **Web UI** | Streamlit | Interactive ticket lookup, tabbed results, and exports |
| **Issue Tracker** | Jira Cloud REST API v3 (`requests`) | Ticket ingestion, JQL search, issue fetch, and comments |
| **LLM Providers** | Groq (`openai/gpt-oss-120b`), Google Gemini (`gemini-3.1-flash-lite`) | Grounded bug triage & test case synthesis |
| **Validation & Data** | Pydantic v2, Pandas, `python-dotenv` | Strict JSON schema validation, CSV parsing, and `.env` config |
| **Testing** | Pytest | 28 automated unit tests across config, dataset, Jira client, ingestion, prompts, and agent |

---

## 6. How to Run Locally (Using Your Own `.env`)

1. **Copy `.env.example` to `.env`** and fill in your own Jira Cloud (`https://your-domain.atlassian.net`) and LLM API credentials.
2. **Install dependencies:**
   ```powershell
   ..\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. **Run unit tests (offline, zero API cost):**
   ```powershell
   ..\.venv\Scripts\python.exe -m pytest -v
   ```
4. **Validate CSV payloads without calling Jira:**
   ```powershell
   ..\.venv\Scripts\python.exe -m src.jira.ingest --dry-run
   ```
5. **Launch the Web UI (or CLI):**
   ```powershell
   ..\.venv\Scripts\python.exe -m streamlit run src/app.py
   # Or single-ticket CLI triage:
   ..\.venv\Scripts\python.exe src\main.py --ticket UI-1
   ```
