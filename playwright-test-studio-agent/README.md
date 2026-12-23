# Playwright Test Studio Agent (`TTACart`)

An interactive **AI-assisted QA & Playwright Test Studio** targeting the **TTACart** demo e-commerce application (`https://app.thetestingacademy.com/playwright/ttacart/`).

> 📖 **Project Documentation:**
> - [plan.md](plan.md) — architecture decisions & phase-by-phase build plan
> - [summary_of_the_project.md](summary_of_the_project.md) — complete setup guide, tech stack, community value & extension roadmap

## Highlights
- **60 Curated Playwright Tests** across `auth`, `inventory`, `cart`, `checkout`, `performance`, and `flaky` suites (`36` pass, `10` bug-exposing fail, `6` performance SLA, `8` flaky/retry).
- **JQL-Style Query Engine (`src/jql/`):** Filter tests dynamically in the UI using queries like `suite = "checkout" AND outcome = "pass"` or `outcome IN ("flaky", "fail")`.
- **Headed Execution & Step Screenshots:** Run selected suites in live **headed mode** with configurable `slow_mo`, retries, automatic step-by-step screenshots, and downloadable HTML/JSON reports.
- **Groq AI Assistant (`src/llm/studio_assistant.py`):** Natural Language → JQL translation and AI QA Triage Summaries in both the Streamlit UI and HTML reports.
- **LangGraph Post-Run Workflow (`src/workflows/post_run_graph.py`):** Conditional-edge `StateGraph` (`passed → log_pass`, `failed → mock_file_bug`, `flaky → mock_quarantine`) in **Mock / Learning Mode** (no real Jira or CI side effects).

## 🛡️ LLM Guardrails & Anti-Hallucination Rules
1. **Prompt-Injection & Length Guard:** Oversized (`> 300` chars) or injection-style NL prompts are blocked before reaching Groq.
2. **Enum & Syntax Post-Validation:** LLM-generated JQL is checked against the exact `TTACart` enums (`suite`, `outcome`, `user`, `priority`) and parsed by `filter_catalog()`—hallucinated fields or values are rejected and fall back deterministically.
3. **Strict Summary Grounding (`temperature=0.1`):** Run summaries pass exact pre-computed totals (`Total / Passed / Failed / Flaky`) with a `system` rule forbidding invented test names, ticket IDs, or unverified fixes.
4. **Post-Generation Hallucination Check:** Any `test_*` identifier cited in an AI summary is verified against the actual executed `summary_rows`; if a non-existent test is cited, the studio automatically falls back to a deterministic summary.

## Quick Start
```powershell
cd playwright-test-studio-agent
..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m playwright install chromium

# Run Streamlit Test Studio UI
python -m streamlit run app.py
```
