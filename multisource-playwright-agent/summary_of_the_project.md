# Summary of the Project — AI-Powered Multi-Source Playwright Test Execution & Reporting Platform

**`multisource-playwright-agent`** is a portfolio-ready QA & AI Automation platform that unifies **Voice commands**, **Plain Text scenarios**, **Jira Bugs/Tasks/User Stories**, and **existing Pytest-Playwright suites** into a single web application with parallel execution, screenshots, AI executive summaries, and email delivery.

---

## 1. Tech Stack

| Component | Technology | Purpose |
| :--- | :--- | :--- |
| **Frontend** | Streamlit + Pandas | 4-tab input studio, headed/headless toggle, How-to-Use guide, inline screenshots, clickable Run History. |
| **Backend API** | FastAPI + Uvicorn | Async REST endpoints (`/api/transcribe`, `/api/jira/issues`, `/api/execute/ai`, `/api/execute/existing`, `/api/reports/{run_id}`). |
| **AI & Voice** | LangChain (`langchain-groq`), Groq (`whisper-large-v3-turbo`, `openai/gpt-oss-120b`) | Voice-to-text, structured Playwright planning, anti-hallucination guardrails, plain-English AI summaries. |
| **Browser Engine** | Playwright Python (`sync` + `async`) + `pytest-xdist` | Headed/headless parallel browser execution, step & failure screenshots, Windows `msedge`/`chrome` fallback. |
| **Integrations** | Jira Cloud REST API v3, SQLite, `smtplib` (Mailtrap) | Live Bug/Task/Story fetching, run history persistence, and HTML report email delivery. |

---

## 2. Step-by-Step Setup From Scratch

### Step 1: Clone & Install
```powershell
git clone https://github.com/debasisk-tech/Minihelpfulprojects.git
cd Minihelpfulprojects\multisource-playwright-agent

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```

### Step 2: Configure `.env` (Free Tier Accounts)
```powershell
copy .env.example .env
```
Fill in your own keys in `.env` (never commit `.env`):
- **Groq (Free):** `GROQ_API_KEY` from [console.groq.com](https://console.groq.com/) (powers both Whisper voice & `openai/gpt-oss-120b`).
- **Jira Cloud (Free):** `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, `JIRA_PROJECT_KEY=TTADEMO`.
- **Mailtrap (Free Sandbox):** `SMTP_HOST=sandbox.smtp.mailtrap.io`, `SMTP_PORT=2525`, `SMTP_USER`, `SMTP_PASS` from [mailtrap.io](https://mailtrap.io/).

### Step 3: Seed the 30 Demo Jira Items (Optional)
```powershell
python -m src.jira.ingest_demo_data --dry-run   # preview 10 Bugs, 10 Tasks, 10 Stories
python -m src.jira.ingest_demo_data             # creates TTADEMO (if needed) & ingests 30 items
```

### Step 4: Run Stage-by-Stage Tests or Full App
```powershell
# Run stage-by-stage unit tests (12 tests across Stages 1-4)
python -m pytest unit_tests/ -v

# Terminal 1: FastAPI Backend (:8000)
python -m uvicorn src.api.main:app --port 8000 --env-file .env

# Terminal 2: Streamlit Frontend (:8501)
python -m streamlit run app.py
```
Open **http://localhost:8501** and expand **📖 How to Use This App** for sample prompts.

---

## 3. How This Helps Users & the QA Community
- **True Multi-Source Execution:** Bridges manual testers (Voice/Text), Jira product/QA teams (Stories/Tasks/Bugs), and SDETs (Pytest-Playwright) in one tool.
- **Safe LLM Engineering:** Demonstrates strict scope guardrails (blocking off-topic/injection prompts) and post-generation grounding checks rather than letting an LLM run arbitrary code.
- **Zero-Risk Email & Browser Testing:** Mailtrap captures all test emails safely, and Playwright always uses isolated browser contexts.

---

## 4. Ideas to Extend Further
1. **Dynamic Selector Discovery:** Add a DOM-inspector tool so the planner can test arbitrary URLs beyond `TTACart`.
2. **Playwright Trace & Video:** Record `.zip` traces and `.webm` videos per parallel context and link them in `/api/reports/{run_id}`.
3. **CI/CD Webhook Trigger:** Trigger `/api/execute/ai` automatically whenever a Jira Story moves to *Ready for QA*.
4. **Cross-Browser Matrix:** Run parallel scenarios simultaneously across Chromium, Firefox, and WebKit.
