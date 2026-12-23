# Summary of the Project — AI-Powered E-Commerce Bug Reporting Agent (Myntra Demo)

This guide explains everything a new learner or developer needs to **clone, configure from scratch using their own free accounts, run, test, and extend** the **ecommerce-bug-reporting-agent** project—with zero shared credentials required.

> For the architectural blueprint and phase-by-phase build history, see [plan.md](plan.md).

> **Disclaimer:** All datasets, Jira tickets, root causes, and resolutions in this project are **100% synthetic** and created strictly for educational/learning purposes. Myntra is used solely as a hypothetical e-commerce case study—this project is not affiliated with Myntra.com and does not represent any real production scenarios or customer data.

---

## 1. What You Get in This Repository
- **300-Bug Synthetic Dataset:** `data/raw/myntra_demo_bug_dataset_300.csv` (`200` Resolved with RCA & Resolution Details + `100` Unresolved in `New`, `Open`, `In Progress`) and cleaned CSVs in `data/processed/`.
- **Jira Cloud REST v3 Integration (`src/jira/`):** Connectivity inspector, idempotent batch CSV ingestion, paginated JQL retrieval, and safe issue creation.
- **RAG Pipeline (`src/rag/`):** LangChain `Document` builder, local `all-MiniLM-L6-v2` embeddings (with ONNX fallback for Windows Smart App Control), persistent ChromaDB vector store, incremental sync, hybrid search, and near-duplicate collapsing.
- **AI Triaging Agent (`src/agent/`):** Groq LLM (`openai/gpt-oss-120b`) extraction + balanced resolved/unresolved search + grounded Category A/B/C recommendations + 12-field structured bug report generator.
- **FastAPI Backend (`src/api/`) + Streamlit UI (`app.py`):** Interactive web app with preview & explicit confirmation before creating any Jira ticket.
- **51 Automated Tests (`tests/`):** Unit, API, and E2E scenario tests.

### Architecture & Triaging Workflow
![System Architecture](docs/images/system_architecture.jpg)

![Triaging and Creation Workflow](docs/images/triaging_and_creation_flow.jpg)

> For full architectural details, Jira custom-field schemas, and security controls, see [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md).

---

## 2. Step-by-Step Setup From Scratch (Using Your Own Accounts)

### Step 1: Clone the Repository & Create a Python Virtual Environment
```powershell
git clone https://github.com/debasisk-tech/Minihelpfulprojects.git
cd Minihelpfulprojects\ecommerce-bug-reporting-agent

# Windows PowerShell (Python 3.10+)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
*(macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`)*

### Step 2: Create Your Own Free Jira Cloud Site & Project
1. Sign up for a free Jira Cloud site at [https://www.atlassian.com/software/jira/free](https://www.atlassian.com/software/jira/free).
2. Create a **Company-managed** Software/Scrum project (recommended key: **`MYNTRASYN`**) so you have full control over screens and custom fields.
3. Generate your personal Atlassian API token at [https://id.atlassian.com/manage-profile/security/api-tokens](https://id.atlassian.com/manage-profile/security/api-tokens).

### Step 3: Get a Free Groq API Key
1. Sign up at [https://console.groq.com/](https://console.groq.com/) and create an API key (`gsk_...`).
2. Default model used in this project: **`openai/gpt-oss-120b`**.

### Step 4: Configure `.env` (Never Commit `.env`)
```powershell
copy .env.example .env
```
Edit `.env` and fill in your own values:
- `JIRA_BASE_URL=https://your-site.atlassian.net`
- `JIRA_EMAIL=your-email@example.com`
- `JIRA_API_TOKEN=your_jira_api_token`
- `JIRA_PROJECT_KEY=MYNTRASYN`
- `GROQ_API_KEY=gsk_your_groq_key`
- `GROQ_MODEL=openai/gpt-oss-120b`

### Step 5: Verify Jira Connectivity
Run the read-only inspection script:
```powershell
python -m src.jira.inspect_jira --verbose
```

### Step 6: Create Jira Custom Fields & Ingest the 300 Synthetic Bugs
You have two options to load the 300 bugs into your new `MYNTRASYN` Jira project:
- **Option A — Jira Cloud CSV Import Wizard (Recommended for learning Jira Admin):**
  - Follow [docs/jira_field_mapping.md](docs/jira_field_mapping.md) and [docs/jira_import_instructions.md](docs/jira_import_instructions.md) to create the 14 custom fields and import `data/processed/jira_import.csv`.
- **Option B — Python Batch Ingestion CLI:**
  - Create the 14 custom fields in Jira, add their `customfield_XXXXX` IDs to `.env` (or leave them commented to embed in Description), then run:
    ```powershell
    python -m src.jira.ingest --dry-run --limit 5   # preview first
    python -m src.jira.ingest                       # ingest all 300 bugs
    python -m src.jira.verify_import                # verify 300 = 200 resolved + 100 unresolved
    ```

### Step 7: Build the Local ChromaDB Vector Index
```powershell
python -m src.rag.ingestion_pipeline --verbose
```
This retrieves all 300 bugs from your Jira project, generates `all-MiniLM-L6-v2` embeddings, and persists the vector index in `data/processed/chroma_bugs/`. Re-running it skips unchanged tickets incrementally.

### Step 8: Run the Backend, Frontend & Tests
1. **Run all 51 automated tests:**
   ```powershell
   python -m pytest -v
   ```
2. **Start FastAPI Backend (Terminal 1, port `8000`):**
   ```powershell
   python -m uvicorn src.api.main:app --port 8000 --env-file .env
   ```
3. **Start Streamlit Frontend (Terminal 2, port `8501`):**
   ```powershell
   python -m streamlit run app.py
   ```
4. Open **http://localhost:8501** and try the sample queries in [docs/SAMPLE_TEST_QUESTIONS.md](docs/SAMPLE_TEST_QUESTIONS.md).

---

## 3. Ideas to Extend & Enhance This Project
- **Cross-Encoder Reranking:** Rerank the top 20 ChromaDB candidates with an ONNX cross-encoder before classification.
- **Screenshot / Log Attachment Upload:** Allow users to attach HAR files or screenshots in Streamlit and upload them to Jira via `POST /rest/api/3/issue/{key}/attachments`.
- **DeepEval Evaluation:** Add automated RAG & triage evaluation metrics using `DeepevalDashboard` (faithfulness, groundedness, and classification accuracy).
- **Slack / Teams Webhook Bot:** Expose `POST /api/bugs/triage` as a Slack slash command for instant triage in engineering channels.
