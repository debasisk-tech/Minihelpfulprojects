# Project Plan — Playwright Test Studio Agent (`TTACart`)

This document captures how **playwright-test-studio-agent** was planned, architected, and built incrementally against the **TTACart** demo e-commerce application (`https://app.thetestingacademy.com/playwright/ttacart/`).

---

## 1. Objectives & Design Decisions
1. **Target Application Discovery:**
   - Inspected `TTACart` (`index.html` + `ttacart.js`), identifying **6 demo personas** (`standard_user`, `locked_out_user`, `problem_user`, `performance_glitch_user`, `error_user`, `visual_user`), **6 products**, and **7 pages/flows**.
   - Leveraged `TTACart`'s built-in quirks (`problem_user` swapped SVGs & broken sort/checkout, `performance_glitch_user` 4,000 ms login delay, `error_user` 30% dropped cart clicks) to create realistic **pass**, **fail**, **performance**, and **flaky** tests.
2. **Suite Sizing (`60` Tests vs. 80–100):**
   - Selected **60** distinct, high-signal tests (`36 pass`, `10 fail`, `6 performance`, `8 flaky`) so headed-mode runs stay fast without repetitive filler.
3. **Lightweight Python Architecture:**
   - Built on **Python `pytest` + `playwright` (sync API)** so the entire stack (POM tests, JQL engine, Groq AI, LangGraph, and Streamlit UI) lives in one Python environment with no `node_modules/` overhead.
4. **Windows Compatibility & Reliability:**
   - Added automatic fallback in `tests/conftest.py` to signed system browsers (`msedge` / `chrome`) when Windows Smart App Control blocks Playwright's bundled `chrome.dll` in headed mode.
   - Updated Page Object URL matchers to handle extensionless server redirects (`/inventory`, `/cart`, `/checkout-step-two`, `/checkout-complete`).

---

## 2. Phase-by-Phase Execution

| Phase | Deliverable | Key Outcomes |
| :---: | :--- | :--- |
| **Phase 1** | **Project Scaffold & Dependencies** | Created `pages/`, `tests/`, `src/`, `unit_tests/`, `reports/`, `.gitignore`, `.env.example`, `pytest.ini`, and installed Playwright + Chromium. |
| **Phase 2** | **Page Object Model & Hooks** | Built `BasePage`, `LoginPage`, `InventoryPage`, `CartPage`, `CheckoutPage`, plus `conftest.py` for `--headed`, `--slowmo`, step/failure screenshots, and per-run JSON logs. |
| **Phase 3** | **60 Playwright Tests** | Implemented `test_auth.py` (12), `test_inventory.py` (18), `test_cart_checkout.py` (16), `test_performance.py` (6), and `test_flaky.py` (8). |
| **Phase 4** | **JQL Engine & Report Runner** | Built `src/jql/catalog.py` & `parser.py` (`=`, `!=`, `~`, `IN`, `AND`, `OR`, `NOT`) and `src/runner/test_runner.py` with standalone HTML & JSON reports. |
| **Phase 5** | **Streamlit Test Studio UI** | Built `app.py` with JQL query bar, quick presets, headed/slowmo/retry controls, inline screenshot gallery, and `.streamlit/config.toml` (`showSidebarNavigation = false`). |
| **Phase 6** | **Groq AI & Guardrails** | Added `src/llm/studio_assistant.py` for **NL → JQL** translation and **AI QA Triage Summaries**, hardened with prompt-injection blocking, enum validation, and post-generation grounding checks. |
| **Phase 7** | **LangGraph Post-Run Workflow** | Added `src/workflows/post_run_graph.py` (`read_result` → `route_by_status` → `log_pass` / `mock_file_bug` / `mock_quarantine`) with labeled Mermaid flowchart and interactive Mock Jira Bug creation in Streamlit. |

---

## 3. Verification Summary
- **Catalog & JQL & LLM & LangGraph Unit Tests (`unit_tests/test_jql_and_llm.py`):** **10/10 passed**.
- **Pytest Collection:** **60/60 Playwright tests** collected cleanly matching `TEST_CATALOG`.
- **Live Headed & Headless Smoke Runs:** Verified passing, bug-catching failure, step-by-step screenshots, `msedge`/`chrome` fallback, and HTML/JSON report generation against `TTACart`.
