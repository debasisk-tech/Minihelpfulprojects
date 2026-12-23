"""Streamlit Test Studio UI for JQL-filtered headed Playwright execution & screenshot reports."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.jql.catalog import TEST_CATALOG
from src.jql.parser import JQLSyntaxError, filter_catalog
from src.llm.studio_assistant import natural_language_to_jql
from src.runner.test_runner import run_selected_tests
from src.utils.config import BASE_URL
from src.workflows.post_run_graph import get_graph_mermaid

st.set_page_config(
    page_title="Playwright Test Studio Agent",
    page_icon="🎭",
    layout="wide",
)

st.markdown(
    """
    <style>
      .studio-hero {
        background: linear-gradient(120deg, #0f172a 0%, #1e3a8a 55%, #0f766e 100%);
        padding: 20px 26px;
        border-radius: 14px;
        color: #f8fafc;
        margin-bottom: 18px;
      }
      .studio-hero h1 { margin: 0 0 6px 0; font-size: 28px; }
      .studio-hero p { margin: 0; color: #cbd5e1; font-size: 14px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    f"""
    <div class="studio-hero">
      <h1>🎭 Playwright Test Studio Agent</h1>
      <p>Target App: <b>{BASE_URL}</b> &nbsp;|&nbsp; 60 Tests (36 Pass · 10 Fail · 6 Performance · 8 Flaky)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

PRESETS = {
    "All 60 Tests": "",
    "Smoke (P0 Pass)": 'priority = "P0" AND outcome = "pass"',
    "Auth Suite": 'suite = "auth"',
    "Inventory & Sorting": 'suite = "inventory"',
    "Cart & Checkout Pass": 'suite IN ("cart", "checkout") AND outcome = "pass"',
    "Bug-Catching Failures": 'outcome = "fail"',
    "Performance SLAs": 'outcome = "performance"',
    "Flaky (error_user)": 'outcome = "flaky"',
}

with st.sidebar:
    st.header("⚙️ Execution Settings")
    headed = st.toggle("Headed Browser Mode", value=True, help="Watch Chromium execute tests live on screen.")
    slowmo = st.slider("SlowMo (ms)", min_value=0, max_value=800, value=150, step=50)
    retries = st.slider("Retries (Flaky Detection)", min_value=0, max_value=3, value=1)
    capture_steps = st.toggle("Capture Step Screenshots", value=True)

    st.markdown("---")
    st.subheader("⚡ Quick JQL Presets")
    for label, preset_q in PRESETS.items():
        if st.button(label, use_container_width=True):
            st.session_state["jql_input"] = preset_q

if "jql_input" not in st.session_state:
    st.session_state["jql_input"] = 'priority = "P0" AND outcome = "pass"'

ai_col1, ai_col2 = st.columns([4, 1])
nl_prompt = ai_col1.text_input(
    "🤖 Ask AI to Build JQL (Groq)",
    placeholder='e.g. Run all P0 checkout tests and any flaky tests',
)
if ai_col2.button("✨ Translate to JQL", use_container_width=True):
    if nl_prompt.strip():
        with st.spinner("Translating to JQL with Groq..."):
            jql_out, used_llm = natural_language_to_jql(nl_prompt)
            st.session_state["jql_input"] = jql_out
            st.session_state["nl_jql_source"] = "Groq AI" if used_llm else "Keyword Fallback"
            st.rerun()

if st.session_state.get("nl_jql_source"):
    st.caption(f"JQL generated via **{st.session_state['nl_jql_source']}**")

jql_query = st.text_input(
    "🔎 JQL Test Filter Query",
    key="jql_input",
    placeholder='e.g. suite = "checkout" AND outcome IN ("pass", "fail") AND priority = "P0"',
    help="Supported fields: id, suite, outcome, user, priority, tag, title, nodeid. Operators: =, !=, ~, IN (...), AND, OR, NOT.",
)

matched_tests = []
jql_error = None
try:
    matched_tests = filter_catalog(jql_query, TEST_CATALOG)
except JQLSyntaxError as exc:
    jql_error = str(exc)

if jql_error:
    st.error(f"JQL Syntax Error: {jql_error}")
else:
    st.success(f"Matched **{len(matched_tests)}** of **{len(TEST_CATALOG)}** test cases.")

    if matched_tests:
        df = pd.DataFrame(
            [
                {
                    "ID": tc.id,
                    "Title": tc.title,
                    "Suite": tc.suite,
                    "Expected": tc.outcome,
                    "User": tc.user,
                    "Priority": tc.priority,
                    "Tags": ", ".join(tc.tags),
                    "NodeID": tc.nodeid,
                }
                for tc in matched_tests
            ]
        )
        st.dataframe(df.drop(columns=["NodeID"]), use_container_width=True, hide_index=True)

        selected_ids = st.multiselect(
            "Optional: Pick specific Test IDs (leave empty to run all matched tests)",
            options=[tc.id for tc in matched_tests],
            default=[],
        )
        to_run = (
            [tc for tc in matched_tests if tc.id in set(selected_ids)]
            if selected_ids
            else matched_tests
        )

        if st.button(f"▶️ Run {len(to_run)} Selected Test(s)", type="primary", use_container_width=True):
            with st.spinner(f"Running {len(to_run)} Playwright test(s) (headed={headed}, slowmo={slowmo}ms)..."):
                run_data = run_selected_tests(
                    nodeids=[tc.nodeid for tc in to_run],
                    headed=headed,
                    slowmo=slowmo,
                    retries=retries,
                    capture_steps=capture_steps,
                )
                st.session_state["last_run"] = run_data

run_data = st.session_state.get("last_run")
if run_data:
    st.markdown("---")
    st.subheader(f"📊 Execution Report — `{run_data['run_id']}`")
    rows = run_data.get("summary_rows", [])
    total = len(rows)
    passed = sum(1 for r in rows if r["status"] == "passed")
    failed = sum(1 for r in rows if r["status"] == "failed")
    flaky = sum(1 for r in rows if r["status"] == "flaky")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Executed", total)
    c2.metric("Passed", passed)
    c3.metric("Failed", failed)
    c4.metric("Flaky (Passed on Retry)", flaky)

    if run_data.get("ai_summary"):
        st.info(f"**🤖 AI QA Triage Summary**\n\n{run_data['ai_summary']}")

    if rows:
        rep_df = pd.DataFrame(
            [
                {
                    "Test": r["name"],
                    "Status": r["status"].upper(),
                    "Duration (ms)": r["duration_ms"],
                    "Retries": r["reruns"],
                    "Screenshots": len(r.get("screenshots", [])),
                }
                for r in rows
            ]
        )
        st.dataframe(rep_df, use_container_width=True, hide_index=True)

        dl1, dl2 = st.columns(2)
        html_file = Path(run_data["html_report"])
        json_file = Path(run_data["json_report"])
        if html_file.exists():
            dl1.download_button(
                "⬇️ Download HTML Report",
                data=html_file.read_bytes(),
                file_name=html_file.name,
                mime="text/html",
                use_container_width=True,
            )
        if json_file.exists():
            dl2.download_button(
                "⬇️ Download JSON Report",
                data=json_file.read_bytes(),
                file_name=json_file.name,
                mime="application/json",
                use_container_width=True,
            )

        st.markdown("### 🔀 LangGraph Post-Run Triage Workflow (Mock / Learning Mode)")
        lg_actions = run_data.get("langgraph_actions", [])
        mock_tickets = st.session_state.setdefault("mock_jira_tickets", {})
        if lg_actions:
            lg_df = pd.DataFrame(
                [
                    {
                        "Test": a["test_name"],
                        "Status": a["status"].upper(),
                        "Graph Route": a["route"],
                        "Mock Action": a["action"],
                    }
                    for a in lg_actions
                ]
            )
            st.dataframe(lg_df, use_container_width=True, hide_index=True)
            for idx, a in enumerate(lg_actions):
                tname = a["test_name"]
                route = a["route"]
                payload = a.get("mock_payload") or {}
                if route == "mock_file_bug":
                    with st.expander(f"🐞 Failed Test Action — {tname}", expanded=True):
                        st.json(payload)
                        if tname in mock_tickets:
                            st.success(
                                f"✅ [MOCK] Jira Bug **{mock_tickets[tname]}** created for `{tname}` "
                                "(Learning Mode — no real Jira ticket was created)."
                            )
                        else:
                            if st.button(
                                f"🐞 Create Mock Jira Bug for {tname}",
                                key=f"mock_jira_btn_{run_data['run_id']}_{idx}",
                                type="primary",
                            ):
                                ticket_num = 101 + len(mock_tickets)
                                mock_key = f"MOCK-JIRA-{ticket_num}"
                                mock_tickets[tname] = mock_key
                                st.rerun()
                elif route == "mock_quarantine":
                    st.warning(
                        f"⚠️ **Quarantined (`{tname}`):** Flaky behavior detected — "
                        "moved to mock quarantine (`@flaky-nightly`) and scheduled for nightly rerun."
                    )
        with st.expander("🗺️ View LangGraph Conditional-Edge Flow Diagram"):
            mermaid_src = get_graph_mermaid()
            components.html(
                f"""
                <div class="mermaid" style="background:#fff;padding:12px;border-radius:8px;">
                {mermaid_src}
                </div>
                <script type="module">
                  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
                  mermaid.initialize({{ startOnLoad: true, theme: 'default' }});
                </script>
                """,
                height=340,
                scrolling=True,
            )
            st.code(mermaid_src, language="mermaid")

        st.markdown("### 📸 Step & Failure Screenshots")
        for r in rows:
            shots = [Path(p) for p in r.get("screenshots", []) if Path(p).exists()]
            with st.expander(f"{r['status'].upper()} | {r['name']} ({len(shots)} screenshot(s))"):
                if r.get("error"):
                    st.code(r["error"][-1200:], language="text")
                if shots:
                    cols = st.columns(min(3, len(shots)))
                    for idx, spath in enumerate(shots):
                        cols[idx % len(cols)].image(str(spath), caption=spath.name, use_container_width=True)
                else:
                    st.caption("No screenshots captured for this test.")

    with st.expander("🖥️ Raw Pytest Console Output"):
        st.code((run_data.get("stdout") or "") + "\n" + (run_data.get("stderr") or ""), language="text")
