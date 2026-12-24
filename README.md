# Mini Helpful Projects 🚀🛠️

A curated repository of standalone, practical mini-projects focused on AI agents, data engineering, and automation. Each project is located in its own subfolder and is fully self-contained with its own dependencies, datasets, tests, and documentation.

---

## 📂 Projects Catalog

| # | Project | Description | Tech Stack | Status |
| :-: | :--- | :--- | :--- | :-: |
| 1 | **[MiniHelloagent](MiniHelloagent/)** | Intelligent CSV FAQ assistant that parses multi-table business documentation and answers customer questions with strict grounding and zero hallucinations. | Streamlit, LangChain, Pandas, Gemini 3.1 Flash, OpenAI | ✅ Active |
| 2 | **[Bugtriage_and_testcasegenarator](Bugtriage_and_testcasegenarator/)** | Jira UI bug ingestion, ticket lookup by ID, AI-assisted bug triage, and structured QA test case generator. | Streamlit, Pandas, Jira REST API, Groq, Gemini | ✅ Active |
| 3 | **[DeepevalDashboard](DeepevalDashboard/)** | Unified DeepEval 4.x framework and live dashboard (`:8203`) evaluating ShopSphere Chatbot (`:8201`) and RAG Explorer (`:8202`) across 25+ metrics. | FastAPI, DeepEval, Groq, Ollama, ChromaDB, Pytest | ✅ Active |
| 4 | **[ecommerce-bug-reporting-agent](ecommerce-bug-reporting-agent/)** | AI-powered e-commerce bug reporting agent with Jira Cloud REST API v3, ChromaDB + ONNX hybrid RAG, Groq `openai/gpt-oss-120b` triage, FastAPI, and Streamlit. | FastAPI, Streamlit, ChromaDB, LangChain, Groq, Jira REST API | ✅ Active |
| 5 | **[playwright-test-studio-agent](playwright-test-studio-agent/)** | Interactive Playwright + Pytest Studio with 60 pass/fail/perf/flaky tests for TTACart, custom JQL filter, Groq AI NL→JQL & guarded run summaries, LangGraph conditional routing, headed execution, and screenshot HTML/JSON reports. | Playwright, Pytest, Streamlit, LangGraph, Groq, Python | ✅ Active |
| 6 | **[multisource-playwright-agent](multisource-playwright-agent/)** | AI-powered multi-source Playwright execution & reporting platform (Voice via Groq Whisper, Plain Text, Existing 15 Tests, and Parallel Jira Bugs/Tasks/Stories via LangChain Async) with headed/headless modes, AI summaries, SQLite history, and Mailtrap email delivery. | FastAPI, Streamlit, Playwright, LangChain, Groq, Jira REST API, SQLite | ✅ Active |
| 7 | *More projects coming soon...* | Future micro-projects, intelligent workflows, and AI tools. | Python | 🚧 Planned |

---

## 📁 Repository Structure

```
Minihelpfulprojects/
├── .gitignore                    # Global rules ignoring all subproject .env and venv files
├── README.md                     # Root catalog and overview (this file)
│
├── MiniHelloagent/               # Project 1: CSV FAQ Assistant
│   ├── .env                      # Local secret keys (ignored by Git)
│   ├── .env.example              # Public template for credentials
│   ├── .gitignore                # Subproject gitignore
│   ├── README.md                 # Project-specific documentation & setup
│   ├── summaryoftheproject.md    # Comprehensive architectural report
│   ├── requirements.txt          # Python dependencies
│   ├── How_to_run_the_app.txt    # Quick commands cheat-sheet
│   ├── Projectrequirements.docx  # Original assignment requirements
│   ├── data/                     # Business policy & FAQ CSV datasets
│   ├── src/                      # Streamlit UI & LangChain agent source
│   └── tests/                    # Automated unit tests
│
├── Bugtriage_and_testcasegenarator/  # Project 2: Jira Bug Triage & Test Case Generator
│   ├── .env                      # Local secret keys (ignored by Git)
│   ├── .env.example              # Public template for Jira, Groq & Gemini credentials
│   ├── .gitignore                # Subproject gitignore
│   ├── README.md                 # Project documentation & setup
│   ├── requirements.txt          # Python dependencies
│   ├── How_to_run_the_app.txt    # Quick commands cheat-sheet
│   ├── Data/                     # 200 UI bugs dataset (jira_ui_bugs_200.csv)
│   ├── src/                      # Streamlit UI, Jira client/ingest & AI triage agent
│   └── tests/                    # Automated unit tests
│
├── DeepevalDashboard/            # Project 3: DeepEval Evaluation Dashboard
│   ├── .env.example              # Public template for LLM judge & Confident AI keys
│   ├── .gitignore                # Subproject gitignore
│   ├── README.md                 # Project documentation & setup
│   ├── requirements.txt          # Python dependencies
│   ├── How_to_run_the_app.txt    # Quick commands cheat-sheet
│   ├── data/                     # Evaluation datasets & saved outputs
│   ├── src/                      # Streamlit UI, evaluator & loader packages
│   └── tests/                    # Automated unit tests
│
└── [Future Projects]/            # Future independent project folders
```

---

## 🔒 Security Across All Projects
- **Zero Credentials in Git:** Every subproject uses a local `.env` file that is strictly ignored by Git.
- The root `.gitignore` applies recursive rules (`**/.env`, `**/.venv/`, `**/secrets.json`) so any new project added to this repository automatically inherits security protection.
- Only `.env.example` templates with empty placeholders are committed.

---

## 🚀 Getting Started

To explore or run any specific project:
1. Navigate into that project's directory (e.g. `cd MiniHelloagent`).
2. Follow the dedicated setup instructions in that project's `README.md`.
