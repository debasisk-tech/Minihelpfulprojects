# ecommerce-bug-reporting-agent

**AI-Powered E-Commerce Bug Reporting Agent (Myntra Demo)** — full-stack RAG + Groq LLM + Jira Cloud REST API v3 application.

> 📖 **Project Plan & New-User Setup Guide:**
> - [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md) — system design document with architecture & workflow diagrams
> - [plan.md](plan.md) — complete architecture & 6-phase build plan
> - [summaryoftheproject.md](summaryoftheproject.md) — step-by-step guide to clone, configure your own Jira/Groq keys, ingest 300 bugs, and run locally
> - [docs/SAMPLE_TEST_QUESTIONS.md](docs/SAMPLE_TEST_QUESTIONS.md) — sample prompts for resolved, unresolved, and new-bug flows

> **Disclaimer:** This project and its 300-bug dataset are **100% synthetic** and created strictly for educational and portfolio purposes. **Myntra** is used solely as a hypothetical e-commerce case study; this repository is not affiliated with Myntra.com and does not represent any real production incidents, internal systems, or customer data.

---

## 🏗️ Architecture Overview

![System Architecture](docs/images/system_architecture.jpg)

> See [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md) for the complete system design, data model, and end-to-end triaging workflow diagram.

---

## 📁 Folder Structure & Purpose

| Path | Purpose |
| :--- | :--- |
| `data/raw/` | Raw 300-bug synthetic CSV (`myntra_demo_bug_dataset_300.csv`). |
| `data/processed/` | Cleaned CSV, Jira import CSV, and local ChromaDB vector store (`chroma_bugs/`, gitignored). |
| `src/config/` & `src/utils/` | Typed configuration loader for Jira Cloud, dataset paths, and Groq LLM settings. |
| `src/data_processing/` | CSV validator (`validate_dataset.py`), summary disambiguator (`clean_dataset.py`), and Jira CSV exporter (`prepare_jira_import.py`). |
| `src/jira/` | Thread-safe Jira Cloud REST v3 client (`client.py`), inspector (`inspect_jira.py`), batch ingestion (`ingest.py`), paginated retriever (`jira_retriever.py`), and issue creator (`jira_issue_creator.py`). |
| `src/rag/` | LangChain document builder (`document_processor.py`), `all-MiniLM-L6-v2` ONNX/SentenceTransformer embeddings (`embedding_service.py`), ChromaDB store (`vector_store.py`), incremental pipeline (`ingestion_pipeline.py`), and hybrid search with near-duplicate collapsing (`semantic_search.py`). |
| `src/agent/` | Groq `openai/gpt-oss-120b` triaging engine (`bug_triage_agent.py`), Category A/B/C classifier (`issue_classifier.py`), grounded responder (`response_generator.py`), and 12-field report generator (`bug_report_generator.py`). |
| `src/api/` | FastAPI backend (`main.py`, `routes.py`, `bug_creation_routes.py`) with configurable CORS & optional `X-API-Key` auth. |
| `app.py` | Colourful Myntra-themed Streamlit frontend (`AI Bug Reporting Assistant`). |
| `tests/` | **51** automated unit, API, and E2E scenario tests. |
| `docs/` | Setup, Jira mapping, validation, retrieval, and E2E test reports. |

---

## 🚀 Quick Start

```powershell
cd ecommerce-bug-reporting-agent
..\.venv\Scripts\Activate.ps1
copy .env.example .env   # add your own JIRA_* and GROQ_API_KEY values

# 1. Run tests
python -m pytest -v

# 2. Start FastAPI backend (Terminal 1)
python -m uvicorn src.api.main:app --port 8000 --env-file .env

# 3. Start Streamlit frontend (Terminal 2)
python -m streamlit run app.py
```

Open **http://localhost:8501** (API docs: **http://127.0.0.1:8000/docs**).

---

## 🔒 Security
- Never commit `.env` or real API keys. Only `.env.example` is tracked in Git.
