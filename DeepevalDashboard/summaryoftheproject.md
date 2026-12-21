# Summary of the Project — DeepEval Dashboard (`DeepevalDashboard`)

A complete guide to the architecture, build plan, engineering decisions, and usage of **DeepevalDashboard**: a unified **DeepEval 4.x** evaluation framework and interactive web dashboard for testing both a **Chatbot** (Subsystem A) and a **RAG Pipeline** (Subsystem B) across **25+ metrics** (33 total catalog entries).

---

## 1. System Architecture

The project connects three local services:

```mermaid
flowchart LR
    U["User / Browser (:8203)"] --> D["DeepEval Dashboard<br/>FastAPI + Grid UI (:8203)"]
    P["pytest CI / CLI"] --> M["metrics_catalog.py<br/>(Single Source of Truth)"]
    D --> M
    M --> J["GroqJudge<br/>openai/gpt-oss-120b"]
    M --> A["Subsystem A: ShopSphere Chatbot<br/>FastAPI + React (:8201)<br/>qwen/qwen3.8-27b"]
    M --> B["Subsystem B: RAG Explorer<br/>FastAPI + ChromaDB (:8202)<br/>qwen/qwen3.8-27b"]
    B --> O["Ollama Embeddings<br/>nomic-embed-text (:11434)"]
```

- **Subsystem A (`01_Chatbot_Shopeasy_chatbot/01_chatbot`, port `8201`):** ShopSphere e-commerce support chatbot (FastAPI backend + built React/Vite frontend) powered by Groq (`qwen/qwen3.8-27b`).
- **Subsystem B (`02_RAG_Explorer/02_rag_explorer`, port `8202`):** Auditable RAG pipeline (`ingest -> chunk -> embed -> ChromaDB -> retrieve -> answer`) using Ollama `nomic-embed-text` for embeddings and Groq (`qwen/qwen3.8-27b`) for generation.
- **Subsystem C (`DeepevalDashboard`, port `8203`):** The DeepEval evaluation framework, shared `metrics_catalog.py`, `pytest` suites, and FastAPI grid dashboard powered by `GroqJudge` (`openai/gpt-oss-120b`).

> **Why two different model families?** Using `qwen/qwen3.8-27b` for the apps under test and `openai/gpt-oss-120b` for the judge avoids self-preference bias when scoring answers.

---

## 2. How We Built It (Step-by-Step Plan & Key Decisions)

### Phase 1: Project Scaffolding & Shared Environment
- Created `DeepevalDashboard/` inside `Minihelpfulprojects/` using the repository's shared Python 3.14 `.venv` (`..\.venv\Scripts\python.exe`).
- Installed `deepeval` (`4.3.7`), `fastapi`, `chromadb`, `ollama`, and `pypdf` while preserving `pydantic==2.14.3` and `pydantic-core==2.50.4` for Python 3.14 / Windows Smart App Control compatibility.
- Audited all environment variables across both apps and DeepEval: confirmed **neither app nor DeepEval requires `OPENAI_API_KEY` or `CONFIDENT_API_KEY`** when running locally with Groq. Simplified all `.env` and `.env.example` / `.env.sample` files to require only `GROQ_API_KEY`.

### Phase 2: Getting Both Target Apps Production-Ready Locally
- **Chatbot (`:8201`):** Installed frontend dependencies and built `frontend/dist` (`npm run build`) so port `8201` serves the React UI directly alongside `/health` and `/chat`.
- **RAG Explorer (`:8202`):**
  - Pulled `nomic-embed-text` (~274 MB) in Ollama for local embeddings.
  - Fixed `templates.TemplateResponse(request, ...)` calls in `02_rag_explorer/app.py` for Starlette 1.10.0 compatibility.
  - Removed the local filesystem `data_dir` path display from `templates/ingest.html` so the UI lists only the bundled filenames.

### Phase 3: Building the DeepEval Framework (`DeepevalDashboard/`)
1. **Judge & Token Accounting (`llm_providers/judge.py`):**
   - Implemented `GroqJudge(DeepEvalBaseLLM)` with a thread lock and 60s rate-limit backoff that catches both `RateLimitError` and DeepEval's wrapped `tenacity.RetryError`.
   - Used `contextvars.ContextVar` (`track_judge_tokens()`) so judge token usage and call counts propagate cleanly across `asyncio.to_thread` calls in `a_generate()`.
2. **Target HTTP Clients (`targets/chatbot.py`, `targets/rag.py`):**
   - Generic HTTP clients configured via `CHATBOT_URL` and `RAG_URL` in `.env`, returning reply text, retrieval context, latency, and `target` token usage.
3. **Customizable Datasets (`datasets/`):**
   - Built-in datasets: **19** golden QA cases (`goldens.py`), **13** safety prompts (`safety.py`), **27** adversarial prompts across 6 techniques (`attacks.py`), and **3** multi-turn conversations (`conversations.py`).
   - Added `datasets/store.py` so users can override or edit datasets via `CUSTOM_DATASET_PATH` in `.env` or directly in the Dashboard UI (`data/custom_datasets.json`).
4. **Single Source of Truth (`metrics_catalog.py`):**
   - Defined all **25 dashboard cards + 8 additional RAG suite metrics** (33 total entries) in `METRIC_SPECS`.
   - Used DeepEval 4.x `SingleTurnParams` and `score >= threshold` semantics across all metrics (including Bias, Toxicity, and PII Leakage, where `1.0` = clean/pass).
   - Wrote G-Eval `evaluation_steps` without `"Score 0 if..."` directives so continuous scoring works as intended.
5. **FastAPI Dashboard UI (`dashboard/`):**
   - Built the dark-themed grid dashboard on port `8203` with:
     - **Target App dropdown** (`Auto`, `Chatbot :8201`, `RAG Explorer :8202`)
     - **Test Cases dropdown** (`1`, `2`, `3`, `5`, `10`, `All`)
     - **Category filter pills** (`Quality`, `Safety`, `G-Eval`, `Conversational`, `Retrieval`, `Security`)
     - **Seed RAG** button & live service status pills
     - **Datasets / Goldens** JSON editor modal (save & reset to defaults)
     - **Two-way Token Bar** (`total · target · judge · calls`) with Reset
     - **Per-card Details modal** showing input, actual output, expected output, retrieved context, score, and judge reason
     - **Static Snapshot scripts** (`dashboard/snapshot/capture.py` & `build_static.py`) for exporting a self-contained HTML report.
6. **Pytest Suites (`tests/`):**
   - `tests/test_00_smoke.py` (`-m smoke`) — verifies both apps are live, RAG is seeded, and the judge responds.
   - `tests/test_config.py` — offline unit tests for configuration and placeholder detection.
   - `tests/chatbot/` (`test_01`..`test_10`) — 10 chatbot test files.
   - `tests/rag/` (`test_01`..`test_12`) — 12 RAG test files.

### Phase 4: Repo Hygiene & Security Audit
- Audited all stageable files under `DeepevalDashboard/` for secrets: **0** `.env` files stageable and **0** real secret hits.
- Updated `DeepevalDashboard/.gitignore` to ignore `**/node_modules/`, `**/dist/`, `**/chroma_db/`, and `**/.deepeval/`, keeping the commit clean (~94 source/test/doc files).

---

## 3. Complete Guide for New Users

### Prerequisites
- Python 3.10+ (tested on Python 3.14.7 in `Minihelpfulprojects/.venv`)
- Node.js (only needed if rebuilding `01_chatbot/frontend`)
- [Ollama](https://ollama.com/) installed with `nomic-embed-text` pulled:
  ```powershell
  ollama pull nomic-embed-text
  ```
- A **Groq API Key** (`gsk_...`)

### Step 1: Configure `.env` Files
Copy `.env.example` / `.env.sample` to `.env` in each of the three folders and add your `GROQ_API_KEY`:
- `DeepevalDashboard\.env` (`GROQ_API_KEY`, `JUDGE_MODEL=openai/gpt-oss-120b`, `CHATBOT_URL`, `RAG_URL`)
- `DeepevalDashboard\01_Chatbot_Shopeasy_chatbot\01_chatbot\.env` (`GROQ_API_KEY`, `CHATBOT_MODEL=qwen/qwen3.8-27b`)
- `DeepevalDashboard\02_RAG_Explorer\02_rag_explorer\.env` (`GROQ_API_KEY`, `RAG_MODEL=qwen/qwen3.8-27b`)

### Step 2: Start the Three Services (3 PowerShell Terminals)
```powershell
# Terminal 1 — Chatbot (:8201)
cd DeepevalDashboard\01_Chatbot_Shopeasy_chatbot\01_chatbot
..\..\..\.venv\Scripts\python.exe -m uvicorn app:app --app-dir backend --port 8201 --env-file .env

# Terminal 2 — RAG Explorer (:8202)
cd DeepevalDashboard\02_RAG_Explorer\02_rag_explorer
..\..\..\.venv\Scripts\python.exe -m uvicorn app:app --port 8202 --env-file .env

# Terminal 3 — DeepEval Dashboard (:8203)
cd DeepevalDashboard
..\.venv\Scripts\python.exe -m uvicorn dashboard.app:app --port 8203 --env-file .env
```

### Step 3: Seed RAG & Run Evaluations
1. Open **http://127.0.0.1:8203** and click **Seed RAG** in the header (or visit `http://127.0.0.1:8202/ingest` and click **Reset + Re-seed**).
2. Use the **Target App** and **Test Cases** dropdowns, then click **Run** on any metric card (or **Run All Visible**).
3. Or run via `pytest` from `DeepevalDashboard/`:
   ```powershell
   ..\.venv\Scripts\python.exe -m pytest -m smoke -v
   ..\.venv\Scripts\python.exe -m pytest tests/test_config.py -v
   ..\.venv\Scripts\python.exe -m pytest -m quality -v
   ..\.venv\Scripts\python.exe -m pytest -m safety -v
   ..\.venv\Scripts\python.exe -m pytest -m security -v
   ..\.venv\Scripts\python.exe -m pytest tests/chatbot -v
   ..\.venv\Scripts\python.exe -m pytest tests/rag -v
   ```

---

## 4. Verification Snapshot
- **Config unit tests (`tests/test_config.py`):** 5 passed.
- **Pytest collection (`--collect-only`):** 43 tests collected across smoke, config, chatbot, and RAG suites.
- **Smoke tests (`-m smoke`):** 3 passed (`test_chatbot_is_up_and_live`, `test_rag_is_up_live_and_seeded`, `test_judge_is_configured_and_responds`).
- **Live dashboard evaluation (`POST /api/run`):** Verified end-to-end against `chatbot` with real scoring and two-way `target` + `judge` token tracking.
