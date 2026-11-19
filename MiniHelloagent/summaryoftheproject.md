# Project Summary: Hello Agent (CSV FAQ Assistant) 🤖📊

A comprehensive summary of the architecture, engineering decisions, workflow, and usage instructions for the **Hello Agent** project.

---

## 1. Executive Summary & Business Objective

### The Story
In many modern organizations (such as e-commerce platforms, financial institutions, healthcare providers, and SaaS startups), critical operational knowledge—such as return policies, credit card terms, hospital visitor guidelines, and product tier quotas—is stored in tabular spreadsheets and CSV files. Customer support representatives, product managers, and operations staff spend significant time manually searching through rows and columns to find answers for customer inquiries.

### The Objective
**Hello Agent** was designed as an internal AI-powered web tool that enables non-technical support agents to:
1. Ingest single or multiple policy and FAQ CSV tables simultaneously.
2. Pose natural language questions (e.g., *"What is the return policy for electronics?"* or *"What is the fee for Foreign transaction?"*).
3. Receive accurate, synthesized, customer-ready answers grounded **strictly** in the uploaded data with **zero hallucinations**.

---

## 2. Core Requirements & Design Principles

### Functional Requirements
- **Multi-CSV Ingestion:** Accepts multiple CSV files simultaneously via a browser uploader or pre-loads standard company knowledge tables.
- **Dataset Previews:** Inspects dataset dimensions (row/column counts) and previews the first 5 rows in dedicated tabs.
- **Natural Language Tabular Reasoning:** Translates user questions into programmatic pandas operations to handle both text extractions and numeric calculations (averages, counts, sums).
- **Strict Grounding Rule (Zero Hallucination):** The agent is explicitly forbidden from using general world knowledge or hallucinating. If information is absent, it responds with the exact fallback:
  > *"I could not find this information in the uploaded files."*
- **Customer-Ready Phrasing:** Responses are formatted in clear, professional English suitable for immediate copy-pasting into customer emails or chats.

### Non-Functional Requirements
- **Deterministic & Safe:** LLM temperature is set to `0.0` to ensure factual, predictable responses.
- **Strict Credential Security:** API keys are never checked into version control and are never exposed in the browser DOM.
- **High Compatibility:** Accommodates Windows Smart App Control (SAC) and Python 3.14 runtime constraints.

---

## 3. System Architecture & End-to-End Dataflow

The system utilizes a modern decoupled architecture where Streamlit handles UI rendering and state caching, while LangChain orchestrates an autonomous DataFrame agent with direct AST execution over in-memory pandas DataFrames.

```mermaid
flowchart TD
    subgraph Client ["User Interface (Streamlit)"]
        User(["Support Representative / User"])
        Upload["File Uploader (Custom CSVs) / Pre-packaged Toggle"]
        QInput["Chat Input & Suggested Question Pills"]
        UIPres["Dataset Preview Tabs & Chat History Display"]
    end

    subgraph Backend ["Python Application Layer"]
        DataLoader["src/tools/data_loader.py<br/>(CSV Parsing & Preview Generation)"]
        Config["src/utils/config.py<br/>(Environment & Key Management)"]
        PromptEngine["src/agent/prompts.py<br/>(Strict Grounding & ReAct Rules)"]
        AgentCore["src/agent/faq_agent.py<br/>(LangChain DataFrame Agent + Error Recovery)"]
    end

    subgraph LLM ["AI Reasoning Engine"]
        LLMModel["Google Gemini / OpenAI<br/>(gemini-3.1-flash-lite / gpt-4o-mini)"]
    end

    User -->|Interacts with| Upload
    User -->|Submits question| QInput
    Upload -->|Binary Stream / Paths| DataLoader
    DataLoader -->|List of DataFrames| AgentCore
    QInput -->|User Prompt| AgentCore
    Config -->|API Keys & Parameters| AgentCore
    PromptEngine -->|System Instruction Prefix| AgentCore
    AgentCore <-->|ReAct Reasoning / Python AST Queries| LLMModel
    AgentCore -->|Grounded Answer| UIPres
    UIPres -->|Presents Response| User
```

---

## 4. Technical Stack & Dependencies

| Layer | Component | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Language** | Python | 3.14.x | Core programming language |
| **Frontend UI** | Streamlit | `>=1.30.0` | Interactive web dashboard and stateful chat |
| **Data Engine** | Pandas | `>=2.0.0` | Tabular data loading, filtering, and indexing |
| **Orchestration** | LangChain / Experimental | `>=0.2.0` | ReAct agent tooling and DataFrame execution |
| **AI Providers** | Google Gemini & OpenAI | `gemini-3.1-flash-lite`, `gpt-4o-mini` | Reasoning, text synthesis, and AST generation |
| **Secrets Engine** | Python-dotenv | `>=1.0.0` | Zero-exposure `.env` environment loading |
| **Testing** | Pytest | `>=8.0.0` | Automated unit testing and verification |

---

## 5. Security & Secrets Protection

Security was built in as a first-class citizen from the initial folder setup:
1. **Repository Protection:** `.gitignore` strictly ignores all variations of secrets (`.env`, `.env.*`, `*.env`, `secrets.json`, `.venv/`, caches).
2. **Template Safe Sharing:** `.env.example` is committed to Git to document configuration keys without values.
3. **Zero Browser DOM Exposure:** In `src/app.py`, API keys are kept strictly in backend memory and are never pre-populated or passed into browser DOM input values.

---

## 6. Key Engineering Challenges Solved

### A. Windows Smart App Control (SAC) Compatibility
- **The Issue:** Windows 11 Smart App Control blocked `.exe` stubs (e.g. `.venv\Scripts\streamlit.exe`) and newly uploaded PyPI binary wheels that lacked established reputation in the Microsoft Intelligent Security Graph.
- **The Solution:** 
  1. Standardized launching via Python module execution (`python -m streamlit run src/app.py`).
  2. Pinned exact wheel versions in `requirements.txt` (`pydantic==2.14.3`, `pydantic-core==2.50.4`, `xxhash==4.0.2`, `jiter==0.17.0`) that have verified reputation and pass Code Integrity checks.

### B. Module Import Resolution
- **The Issue:** Running `python src/main.py` caused `ModuleNotFoundError: No module named 'src'` because Python placed `src/` as the root of `sys.path`.
- **The Solution:** Added dynamic project root resolution at the very entry of `src/main.py` and `src/app.py`.

### C. Output Parser Resilience (ReAct Prefixing)
- **The Issue:** When answering queries (such as foreign transaction fees), the LLM synthesized the correct answer directly without prefixing `Final Answer:`, causing LangChain's ReAct parser to trigger an `OUTPUT_PARSING_FAILURE`.
- **The Solution:**
  1. Enabled `handle_parsing_errors=True` in `AgentExecutor`.
  2. Implemented regex-based recovery in `ask_faq_agent` that extracts and returns the answer cleanly from the output parser error message.
  3. Reinforced system prompt formatting rules in `src/agent/prompts.py`.

---

## 7. Knowledge Datasets Included

Located in the `data/` folder:
- **`ecommerce_faqs.csv`:** Shipping windows, warranty coverage, restocking fees (15%), and return policies (30 days).
- **`credit_card_terms.csv`:** APR ranges, cashback structures, foreign transaction fees (3%), and penalty fees.
- **`hospital_policy.csv`:** Visiting hours (10:00 AM - 8:00 PM), ICU limits, payment options, and compliance.
- **`saas_docs.csv`:** Plan levels (Free, Pro, Enterprise), daily API limits (1,000 req/day for Free), and SLAs.

Users can also upload custom CSV files dynamically via the Streamlit interface.

---

## 8. How to Run the Project

### Prerequisites
Ensure your virtual environment is active and dependencies are installed:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Configure Credentials
Ensure your API key is in `.env`:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
# Or OpenAI key:
# OPENAI_API_KEY=your_openai_api_key_here
```

### Launch the Streamlit Web UI (Recommended)
```powershell
python -m streamlit run src/app.py
```
*Open your browser at `http://localhost:8501`.*

### Launch the Interactive Terminal CLI
```powershell
python src/main.py --cli
```

### Run Automated Unit Tests
```powershell
python -m pytest
```

---

## 9. Verification & Quality Assurance Summary

| Test Area | Scope | Result |
| :--- | :--- | :--- |
| **Unit Tests** | CSV loader, buffer loader, dataset summary, prompt checks | 7 / 7 Passed (`pytest`) |
| **Grounding Test** | Unanswerable questions (e.g. world geography) | Triggers fallback (*"I could not find this information in the uploaded files."*) |
| **Lookups & Terms** | Complex policy lookups (e.g. 3% foreign transaction fee) | Verified & Accurate |
| **UI Security** | Browser DOM element inspection | Zero credentials visible |
| **Git Hygiene** | Status check (`git status --ignored`) | `.env` strictly ignored, clean tree |
