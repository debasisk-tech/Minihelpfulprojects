# Summary of the Project — Playwright Test Studio Agent

**Playwright Test Studio Agent** is an interactive, AI-assisted QA Automation Studio built for learning, demonstrating, and extending modern end-to-end testing workflows. It combines **Playwright**, **Pytest**, a custom **JQL query engine**, **Groq LLM** (with strict guardrails), **LangGraph** conditional workflows, and a **Streamlit** control panel.

---

## 1. Tech Stack

| Layer | Technology | Role |
| :--- | :--- | :--- |
| **Browser Automation** | `playwright` (Sync Python API) | Headed & headless Chromium/Edge/Chrome execution, step screenshots, failure screenshots. |
| **Test Framework** | `pytest`, `pytest-rerunfailures` | 60 POM test cases, markers, retry-based flaky detection (`reruns`). |
| **Query Engine** | Custom Python Parser (`src/jql/`) | JQL-style filtering (`suite`, `outcome`, `user`, `priority`, `tag`, `AND`, `OR`, `NOT`, `IN`, `~`). |
| **AI & Guardrails** | `groq` (`openai/gpt-oss-120b`) | Natural Language → JQL translation + AI QA Triage Summaries with anti-hallucination verification. |
| **Agent Workflow** | `langgraph` (`StateGraph`) | Post-run conditional routing (`passed → log_pass`, `failed → mock_file_bug`, `flaky → mock_quarantine`). |
| **UI & Reporting** | `streamlit`, `pandas`, HTML/JSON | Interactive Test Studio, live Mermaid flowchart, inline screenshot gallery, downloadable reports. |

---

## 2. How to Set Up & Use This Project

### Step 1: Clone & Install Dependencies
```powershell
git clone https://github.com/debasisk-tech/Minihelpfulprojects.git
cd Minihelpfulprojects\playwright-test-studio-agent

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium
```

### Step 2: Configure `.env` (Optional for Groq AI)
```powershell
copy .env.example .env
```
- Add your free Groq API key (`GROQ_API_KEY=gsk_...`) from [console.groq.com](https://console.groq.com/) if you want live **Natural Language → JQL** and **AI QA Run Summaries**. *(If left blank, the app still works using built-in deterministic fallbacks.)*

### Step 3: Launch the Test Studio
```powershell
python -m streamlit run app.py
```
Open **http://localhost:8501**:
1. **Filter Tests:** Type plain English in **Ask AI to Build JQL** (e.g., *"Run all P0 checkout tests and any flaky tests"*), use a sidebar **Quick JQL Preset**, or write JQL directly (e.g., `outcome IN ("pass", "fail", "flaky") AND priority = "P0"`).
2. **Configure Execution:** Toggle **Headed Browser Mode**, adjust **SlowMo (ms)**, **Retries**, and **Capture Step Screenshots**.
3. **Run & Inspect:** Click **Run Selected Test(s)** to watch the browser run live, then review:
   - **AI QA Triage Summary**
   - **LangGraph Post-Run Triage Workflow** (click **Create Mock Jira Bug** on failed tests, inspect **Quarantined** flaky notices, and view the labeled Mermaid flow diagram)
   - **Step & Failure Screenshots** + **Downloadable HTML / JSON Reports**

---

## 3. How This Helps Users & the QA Community
- **Bridges QA & AI Engineering:** Demonstrates practical, non-gimmicky ways to pair deterministic Playwright automation with LLMs and LangGraph.
- **Teaches Flaky & Performance Testing:** Uses real-world simulated personas (`error_user` 30% click drops, `performance_glitch_user` 4s delay, `problem_user` UI/sort bugs) instead of toy `assert True` examples.
- **Production-Minded Guardrails:** Shows how to protect LLM features with prompt-injection checks, enum validation, and post-generation grounding verification.

---

## 4. Ideas to Extend & Future Possibilities
1. **Real Jira Integration:** Connect the `mock_file_bug` LangGraph node to Jira Cloud REST API v3 (like `ecommerce-bug-reporting-agent`) to auto-draft/create real Jira tickets after human confirmation.
2. **CI/CD Quarantine Persistence:** Have `mock_quarantine` open a GitHub PR or update a `quarantine.json` manifest for nightly-only execution.
3. **Trace & Video Viewer:** Enable Playwright `context.tracing.start()` and embed downloadable `.zip` traces or `.webm` videos alongside screenshots.
4. **Multi-App Target Support:** Parameterize `BASE_URL` and POM adapters so users can point the Studio at their own staging web apps.
5. **Visual Regression Diffing:** Add pixel-diff comparisons for `visual_user` screenshots using `Pillow` or `pixelmatch`.
