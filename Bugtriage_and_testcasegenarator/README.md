# Bugtriage_and_testcasegenarator 🐞🧪

An AI-powered **Jira Bug Triage & Test Case Generator** project.

> 📖 **Project Plan & Architecture Summary:**
> - See [`plan.md`](plan.md) for the phase-by-phase engineering plan.
> - See [`Summary_of_the_project.md`](Summary_of_the_project.md) for the QA Proof of Concept (POC) overview, architecture diagram, and engineering decisions.

## 🎯 Workflow
1. **Ingest Test Dataset to Jira:** Upload the 200 synthetic UI bug records from [`Data/jira_ui_bugs_200.csv`](Data/jira_ui_bugs_200.csv) into a Jira project via the Jira REST API (leaving `Root Cause`, `Resolution`, and `Test Cases` empty to prevent ground-truth leakage).
2. **Fetch Ticket by ID:** Enter a Jira ticket ID (e.g., `UI-1` or `UI-105`) in the app to fetch all ticket fields, environment details, steps to reproduce, and comments from Jira.
3. **Grounded AI Bug Triage:** Analyze the ticket under [`Anti-HallucinationRule.md`](Anti-HallucinationRule.md) to classify severity, priority, affected module, triage decision, and low-confidence root-cause hypotheses.
4. **Test Case Generation:** Generate structured QA test cases (**Positive**, **Negative**, **Boundary**, **Exploratory**, and **Regression**) with Markdown/JSON export and optional Jira commenting.

---

## 🔒 Security & Secrets Management
- **Never commit `.env` or credential files** to Git.
- Both the repository root [`.gitignore`](../.gitignore) and local [`.gitignore`](.gitignore) ignore `.env`, `.env.*`, `secrets.json`, and private keys.
- Use [`.env.example`](.env.example) as the template for Jira, Groq, and Gemini credentials.

---

## 📁 Project Structure

```
Bugtriage_and_testcasegenarator/
├── .env                          # Local secret keys (ignored by Git)
├── .env.example                  # Public template for Jira, Groq & Gemini credentials
├── .gitignore                    # Subproject Git exclusion rules
├── README.md                     # Project documentation & setup guide
├── plan.md                       # Complete phase-by-phase implementation plan
├── Summary_of_the_project.md     # QA POC overview, architecture & future use cases
├── Anti-HallucinationRule.md     # Grounded QA verification & anti-hallucination rules
├── How_to_run_the_app.txt        # Quick commands cheat-sheet
├── requirements.txt              # Python dependencies
├── Data/
│   └── jira_ui_bugs_200.csv      # 200 UI bug records for Jira ingestion
├── src/
│   ├── __init__.py
│   ├── app.py                    # Streamlit web application
│   ├── main.py                   # Entry point for Web UI or CLI
│   ├── jira/
│   │   ├── __init__.py
│   │   ├── client.py             # Jira Cloud REST API client (fetch & create)
│   │   └── ingest.py             # Bulk CSV-to-Jira ingestion script
│   ├── agent/
│   │   ├── __init__.py
│   │   ├── prompts.py            # Triage & test case generation prompts
│   │   └── triage_agent.py       # AI triage & test case generator logic
│   ├── tools/
│   │   ├── __init__.py
│   │   └── dataset_loader.py     # CSV loader & schema validator
│   └── utils/
│       ├── __init__.py
│       └── config.py             # Environment config for Jira, Groq & Gemini settings
└── tests/
    ├── __init__.py
    ├── test_config.py            # Config & placeholder detection tests
    ├── test_dataset.py           # Dataset integrity & schema tests
    ├── test_ingest.py            # Jira ingestion mapping & idempotency tests
    ├── test_jira_client.py       # Jira REST API client & ADF parsing tests
    ├── test_prompts.py           # Anti-hallucination prompt builder tests
    └── test_triage_agent.py      # Triage agent JSON parsing & provider tests
```

---

## 🚀 Quick Start

### 1. Environment & Dependencies
From the repository root (or using the root `.venv`):
```powershell
cd Bugtriage_and_testcasegenarator
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
*(Or create a local `.venv` inside this folder if you prefer isolated dependencies.)*

### 2. Configure Credentials in `.env`
Fill in your Jira Cloud and LLM credentials (Groq and/or Google Gemini) in `.env`:
```ini
JIRA_BASE_URL=https://your-domain.atlassian.net
JIRA_EMAIL=your-email@example.com
JIRA_API_TOKEN=your_jira_api_token_here
JIRA_PROJECT_KEY=UI

LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b

# Optional Google Gemini Configuration
# GEMINI_API_KEY=your_gemini_api_key_here
# GEMINI_MODEL=gemini-3.1-flash-lite
```

### 3. Validate the Dataset (Dry Run)
```powershell
..\.venv\Scripts\python.exe -m src.jira.ingest --dry-run
```

### 4. Launch the Streamlit App (or CLI)
```powershell
..\.venv\Scripts\python.exe -m streamlit run src/app.py
# Or triage a single ticket from the CLI:
..\.venv\Scripts\python.exe src\main.py --ticket UI-1
```

### 5. Run Automated Tests
```powershell
..\.venv\Scripts\python.exe -m pytest
```
