# DeepevalDashboard

Unified **DeepEval 4.x** evaluation framework and live dashboard (port **`8203`**) for testing **Subsystem A (ShopSphere Chatbot, `:8201`)** and **Subsystem B (RAG Explorer, `:8202`)** across **25+ metrics** (33 total catalog entries).

> 📖 **Full walkthrough & architecture guide:** See [summaryoftheproject.md](summaryoftheproject.md) for the complete build plan, module breakdown, and step-by-step usage guide.

---

## 📁 Project Structure

```
DeepevalDashboard/
├── .env                      # Local keys & URLs (gitignored; only GROQ_API_KEY required)
├── .env.example              # Public environment template
├── .gitignore                # Subproject git exclusions
├── pytest.ini                # Pytest markers (smoke, quality, safety, geval, retrieval, security, chatbot, rag)
├── conftest.py               # Shared pytest fixtures (chatbot_target, rag_target, judge)
├── metrics_catalog.py        # Single source of truth for all 25+ metrics, thresholds, and runners
├── llm_providers/
│   └── judge.py              # GroqJudge (openai/gpt-oss-120b) with lock + 60s rate-limit backoff & token tracking
├── targets/
│   ├── chatbot.py            # HTTP client for Subsystem A (http://127.0.0.1:8201)
│   └── rag.py                # HTTP client for Subsystem B (http://127.0.0.1:8202)
├── datasets/
│   ├── store.py              # Loads built-in datasets + custom JSON overrides (CUSTOM_DATASET_PATH / UI editor)
│   ├── goldens.py            # 19 golden QA cases
│   ├── safety.py             # 13 safety prompts (bias, toxicity, PII)
│   ├── attacks.py            # 27 adversarial prompts across 6 techniques
│   └── conversations.py      # 3 multi-turn conversations
├── dashboard/
│   ├── app.py                # FastAPI server on port 8203
│   ├── templates/index.html  # Grid UI with target/case-count selectors, token bar & dataset editor
│   ├── static/style.css      # Dashboard styles
│   └── snapshot/             # capture.py + build_static.py for static HTML showcase
├── tests/
│   ├── test_00_smoke.py      # Free smoke/sanity checks (apps up, live mode, RAG seeded, judge responds)
│   ├── test_config.py        # Config unit tests
│   ├── chatbot/              # 10 chatbot pytest files
│   └── rag/                  # 12 RAG pytest files
└── data/                     # Custom dataset JSON overrides & artifacts
```

---

## ⚙️ Environment Setup (`.env`)

Only **`GROQ_API_KEY`** is required (`CONFIDENT_API_KEY` and `OPENAI_API_KEY` are **not** needed):

```powershell
cd DeepevalDashboard
copy .env.example .env
```

Edit `.env` and set your `GROQ_API_KEY`. You can also customize `CHATBOT_URL`, `RAG_URL`, `JUDGE_MODEL`, or `CUSTOM_DATASET_PATH` to point the framework at any compatible chatbot/RAG server or custom golden dataset JSON.

---

## 🚀 Running the Dashboard (`http://127.0.0.1:8203`)

1. Ensure Subsystem A (`8201`) and Subsystem B (`8202`) are running.
2. Start the DeepEval Dashboard:
   ```powershell
   ..\.venv\Scripts\python.exe -m uvicorn dashboard.app:app --port 8203 --env-file .env
   ```
3. Open **http://127.0.0.1:8203**:
   - **Target App dropdown:** Switch between `Auto (Card Default)`, `Chatbot (:8201)`, or `RAG Explorer (:8202)`.
   - **Test Cases dropdown:** Choose `1`, `2`, `3`, `5`, `10`, or `All` cases per metric run.
   - **Seed RAG:** Click **Seed RAG** in the header if RAG Explorer has `0` chunks.
   - **Datasets / Goldens:** View, edit, save, or reset `goldens`, `safety`, `attacks`, and `conversations` JSON directly from the UI.
   - **Token Accounting:** Every card and the header track `target` tokens vs. `judge` tokens and call counts.

---

## 🧪 Running `pytest` Suites

```powershell
cd DeepevalDashboard

# 1. Smoke & sanity check (verifies both apps are live, RAG is seeded, and judge responds)
..\.venv\Scripts\python.exe -m pytest -m smoke -v

# 2. Config unit tests (offline, zero tokens)
..\.venv\Scripts\python.exe -m pytest tests/test_config.py -v

# 3. Run by category marker
..\.venv\Scripts\python.exe -m pytest -m quality -v
..\.venv\Scripts\python.exe -m pytest -m safety -v
..\.venv\Scripts\python.exe -m pytest -m security -v
..\.venv\Scripts\python.exe -m pytest -m retrieval -v

# 4. Run by target subsystem
..\.venv\Scripts\python.exe -m pytest tests/chatbot -v
..\.venv\Scripts\python.exe -m pytest tests/rag -v
```
