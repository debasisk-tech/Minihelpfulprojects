"""Streamlit UI for AI-Powered Multi-Source Playwright Test Execution & Reporting Platform."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="Multi-Source Playwright AI Platform",
    page_icon="🎭",
    layout="wide",
)

st.markdown(
    """
    <style>
      .hero-box {
        background: linear-gradient(125deg, #0f172a 0%, #1d4ed8 55%, #0d9488 100%);
        padding: 20px 26px;
        border-radius: 14px;
        color: #f8fafc;
        margin-bottom: 18px;
      }
      .hero-box h1 { margin: 0 0 6px 0; font-size: 26px; }
      .hero-box p { margin: 0; color: #cbd5e1; font-size: 14px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-box">
      <h1>🎭 AI-Powered Multi-Source Playwright Test Execution & Reporting Platform</h1>
      <p>Voice (Groq Whisper) · Plain Text · Existing Pytest Suite (15) · Jira Bugs/Tasks/Stories (LangChain Async Parallel) · Mailtrap Email</p>
    </div>
    """,
    unsafe_allow_html=True,
)

with st.expander("📖 How to Use This App (Quick Guide & Sample Prompts)", expanded=False):
    st.markdown(
        """
        **1. Choose Your Execution Settings (Left Sidebar):**
        - **Headed Browser Mode:** Turn **ON** to watch Playwright run live in an isolated browser window, or **OFF** for fast headless runs.
        - **Email Report To (Optional):** Enter any email address (e.g., `qa-team@example.com`) to deliver the consolidated HTML report via **Mailtrap/SMTP**, or leave blank to view & download in the app.

        **2. Pick Any of the 4 Test Input Sources:**
        - **🎤 Voice Command:** Record your instruction, click **Transcribe Audio (Groq Whisper)**, review/edit the text, and click **Execute Voice Scenario**.
        - **✍️ Plain Text:** Type a test scenario (e.g., *"Log in as standard_user, add TTA Practice Backpack and TTA Bike Light, and verify 8% checkout tax"*). Off-topic prompts are blocked by strict guardrails.
        - **🧪 Existing Tests (15):** Filter by `pass`, `fail`, or `flaky`, select specific tests (or leave blank to run all filtered), and run in parallel via `pytest-xdist`.
        - **🎫 Jira (Bugs · Tasks · Stories):** Multi-select any combination of Bugs, Tasks, and User Stories from `TTADEMO` and click **Execute Selected Jira Item(s) in Parallel** (powered by LangChain Async + Playwright Async).

        **3. View, Download & Revisit Reports:**
        - Check the **AI Consolidated Summary**, **Step & Failure Screenshots**, and **Download Consolidated HTML Report** below the tabs, or open **📜 Run History** and click **Open Report** on any past run.
        """
    )

with st.sidebar:
    st.header("⚙️ Execution & Delivery")
    api_url = st.text_input("FastAPI Backend URL", value="http://127.0.0.1:8000").rstrip("/")
    headed = st.toggle("Headed Browser Mode", value=False, help="Off = Headless, On = Watch Chromium/Edge live.")
    slowmo = st.slider("SlowMo (ms)", min_value=0, max_value=600, value=100, step=50)
    retries = st.slider("Pytest Retries (Existing Suite)", min_value=0, max_value=3, value=1)

    st.markdown("---")
    recipient_email = st.text_input(
        "📧 Email Report To (Optional)",
        placeholder="e.g. qa-team@example.com",
        help="Leave blank to view & download in the app. When provided, sends via Mailtrap/SMTP.",
    )

    st.markdown("---")
    try:
        h = requests.get(f"{api_url}/health", timeout=4.0).json()
        st.success(
            f"Backend Online | Jira `{h.get('jira_project')}`: "
            f"{'✅' if h.get('jira_configured') else '⚠️'} | "
            f"Groq: {'✅' if h.get('groq_configured') else '⚠️'} | "
            f"SMTP: {'✅' if h.get('smtp_configured') else '⚠️'}"
        )
    except Exception:
        st.error("Backend Offline — start uvicorn on port 8000.")


def _post_execute(endpoint: str, payload: dict[str, Any], spinner_msg: str) -> None:
    with st.spinner(spinner_msg):
        try:
            resp = requests.post(f"{api_url}{endpoint}", json=payload, timeout=180.0)
            if not resp.ok:
                try:
                    detail = resp.json().get("detail", resp.text)
                except ValueError:
                    detail = resp.text
                st.warning(f"⚠️ {detail}")
            else:
                st.session_state["last_run"] = resp.json()
        except Exception as exc:
            st.error(f"Backend error: {exc}")


tab_voice, tab_text, tab_existing, tab_jira, tab_history = st.tabs(
    ["🎤 Voice Command", "✍️ Plain Text", "🧪 Existing Tests (15)", "🎫 Jira (Bugs · Tasks · Stories)", "📜 Run History"]
)

# --- TAB 1: VOICE COMMAND ---
with tab_voice:
    st.subheader("🎤 Execute Test from Voice Command")
    audio_val = st.audio_input("Record your test instruction (e.g. 'Log in as standard user and verify 8% checkout tax')")
    if audio_val is not None:
        if st.button("🗣️ Transcribe Audio (Groq Whisper)", type="secondary"):
            with st.spinner("Transcribing with whisper-large-v3-turbo..."):
                files = {"file": ("voice.wav", audio_val.getvalue(), "audio/wav")}
                tr = requests.post(f"{api_url}/api/transcribe", files=files, timeout=30.0)
                if tr.ok:
                    st.session_state["voice_transcript"] = tr.json()["transcript"]
                else:
                    st.error(f"Transcription error: {tr.text}")

    transcript = st.text_area(
        "Transcribed Voice Command (editable before execution)",
        key="voice_transcript",
        placeholder="Click record above, transcribe, or type to test...",
        height=90,
    )
    if st.button("▶️ Execute Voice Scenario", type="primary", disabled=not transcript.strip()):
        _post_execute(
            "/api/execute/ai",
            {
                "items": [
                    {
                        "source_id": "VOICE-01",
                        "source_type": "voice",
                        "title": transcript[:70],
                        "instruction_text": transcript,
                    }
                ],
                "headed": headed,
                "slowmo": slowmo,
                "recipient_email": recipient_email,
            },
            "LangChain planning & executing voice command in Playwright...",
        )

# --- TAB 2: PLAIN TEXT ---
with tab_text:
    st.subheader("✍️ Execute Test from Plain Text Scenario")
    plain_text = st.text_area(
        "Describe what you want to test on TTACart",
        placeholder="e.g. Log in as standard_user, add TTA Practice Backpack and TTA Bike Light, go to checkout, and verify 8% tax calculation.",
        height=110,
    )
    if st.button("▶️ Execute Plain Text Scenario", type="primary", disabled=not plain_text.strip()):
        _post_execute(
            "/api/execute/ai",
            {
                "items": [
                    {
                        "source_id": "TEXT-01",
                        "source_type": "text",
                        "title": plain_text[:70],
                        "instruction_text": plain_text,
                    }
                ],
                "headed": headed,
                "slowmo": slowmo,
                "recipient_email": recipient_email,
            },
            "LangChain planning & executing plain-text scenario in Playwright...",
        )

# --- TAB 3: EXISTING PLAYWRIGHT TESTS ---
with tab_existing:
    st.subheader("🧪 Run Existing Playwright Test Cases (Parallel via pytest-xdist)")
    try:
        ex_data = requests.get(f"{api_url}/api/tests/existing", timeout=5.0).json().get("tests", [])
    except Exception:
        ex_data = []

    if ex_data:
        ex_df = pd.DataFrame(ex_data)
        st.dataframe(ex_df[["id", "category", "title", "nodeid"]], use_container_width=True, hide_index=True)
        cat_filter = st.multiselect("Filter by Category", ["pass", "fail", "flaky"], default=["pass", "fail"])
        filtered = [t for t in ex_data if t["category"] in cat_filter]
        picked = st.multiselect(
            "Select Specific Tests (leave empty to run all filtered tests)",
            options=[f"{t['id']} | {t['title']}" for t in filtered],
        )
        selected_tests = (
            [t for t in filtered if f"{t['id']} | {t['title']}" in set(picked)]
            if picked
            else filtered
        )
        if st.button(f"▶️ Run {len(selected_tests)} Existing Test(s)", type="primary", disabled=not selected_tests):
            _post_execute(
                "/api/execute/existing",
                {
                    "nodeids": [t["nodeid"] for t in selected_tests],
                    "headed": headed,
                    "slowmo": slowmo,
                    "retries": retries,
                    "recipient_email": recipient_email,
                },
                f"Running {len(selected_tests)} Playwright test(s)...",
            )

# --- TAB 4: JIRA BUGS / TASKS / STORIES ---
with tab_jira:
    st.subheader("🎫 Execute Jira Stories, Tasks & Bugs in Parallel (LangChain Async)")
    c_ref, _ = st.columns([1, 3])
    if c_ref.button("🔄 Refresh Jira Issues") or "jira_issues" not in st.session_state:
        try:
            jr = requests.get(f"{api_url}/api/jira/issues", timeout=15.0)
            if jr.ok:
                st.session_state["jira_issues"] = jr.json().get("issues", [])
            else:
                st.error(f"Could not fetch Jira issues: {jr.text}")
        except Exception as exc:
            st.warning(f"Jira fetch unavailable: {exc}")

    issues = st.session_state.get("jira_issues", [])
    if issues:
        bugs = [i for i in issues if i["issue_type"].lower() == "bug"]
        tasks = [i for i in issues if i["issue_type"].lower() == "task"]
        stories = [i for i in issues if i["issue_type"].lower() == "story"]

        col_b, col_t, col_s = st.columns(3)
        sel_bugs = col_b.multiselect(
            f"🐞 Jira Bugs ({len(bugs)})",
            options=[f"{i['key']}: {i['summary']}" for i in bugs],
        )
        sel_tasks = col_t.multiselect(
            f"✅ Jira Tasks ({len(tasks)})",
            options=[f"{i['key']}: {i['summary']}" for i in tasks],
        )
        sel_stories = col_s.multiselect(
            f"📖 Jira User Stories ({len(stories)})",
            options=[f"{i['key']}: {i['summary']}" for i in stories],
        )

        chosen_labels = set(sel_bugs + sel_tasks + sel_stories)
        chosen_items = [i for i in issues if f"{i['key']}: {i['summary']}" in chosen_labels]

        if st.button(
            f"⚡ Execute {len(chosen_items)} Selected Jira Item(s) in Parallel",
            type="primary",
            disabled=not chosen_items,
            use_container_width=True,
        ):
            payload_items = [
                {
                    "source_id": it["key"],
                    "source_type": f"jira_{it['issue_type'].lower()}",
                    "title": it["summary"],
                    "instruction_text": f"{it['summary']}\n{it['description']}",
                }
                for it in chosen_items
            ]
            _post_execute(
                "/api/execute/ai",
                {
                    "items": payload_items,
                    "headed": headed,
                    "slowmo": slowmo,
                    "recipient_email": recipient_email,
                },
                f"LangChain async planning & executing {len(chosen_items)} Jira item(s) in parallel...",
            )

# --- TAB 5: SQLITE RUN HISTORY ---
with tab_history:
    st.subheader("📜 Execution History (SQLite)")
    try:
        hist = requests.get(f"{api_url}/api/history", timeout=5.0).json().get("runs", [])
        if hist:
            hist_df = pd.DataFrame(hist)
            hist_df["report_url"] = hist_df["run_id"].apply(lambda rid: f"{api_url}/api/reports/{rid}")
            hist_df = hist_df.drop(columns=["html_report"], errors="ignore")
            st.dataframe(
                hist_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "report_url": st.column_config.LinkColumn(
                        "HTML Report",
                        display_text="Open Report",
                    )
                },
            )
        else:
            st.info("No runs recorded yet.")
    except Exception:
        st.warning("Connect backend to view run history.")

# --- CONSOLIDATED REPORT VIEWER ---
last_run = st.session_state.get("last_run")
if last_run:
    st.markdown("---")
    st.subheader(f"📊 Consolidated Execution Report — `{last_run['run_id']}`")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total", last_run["total"])
    m2.metric("Passed", last_run["passed"])
    m3.metric("Failed", last_run["failed"])
    m4.metric("Flaky", last_run["flaky"])

    if last_run.get("ai_summary"):
        st.info(f"**🤖 AI Consolidated Summary**\n\n{last_run['ai_summary']}")

    email_st = last_run.get("email_status")
    if email_st:
        if email_st.get("status") == "sent":
            st.success(f"📧 Report emailed to **{email_st['recipient']}** (check your Mailtrap inbox!).")
        else:
            st.warning(f"Email delivery issue: {email_st.get('detail')}")

    html_path = Path(last_run["html_report_path"])
    dl_col, em_col = st.columns(2)
    if html_path.exists():
        dl_col.download_button(
            "⬇️ Download Consolidated HTML Report",
            data=html_path.read_bytes(),
            file_name=html_path.name,
            mime="text/html",
            use_container_width=True,
        )
        if em_col.button("📧 Email This Report Now", use_container_width=True, disabled=not recipient_email.strip()):
            er = requests.post(
                f"{api_url}/api/email-report",
                json={
                    "recipient_email": recipient_email,
                    "run_id": last_run["run_id"],
                    "html_report_path": str(html_path),
                    "summary_text": f"{last_run['passed']}/{last_run['total']} passed",
                },
                timeout=20.0,
            )
            if er.ok:
                st.success(f"📧 Sent to **{recipient_email}**!")
            else:
                st.error(f"Email failed: {er.text}")

    for r in last_run.get("results", []):
        shots = [Path(s) for s in r.get("screenshots", []) if Path(s).exists()]
        with st.expander(f"{r['status'].upper()} | {r['item_id']} — {r['title']} ({r['duration_ms']} ms)", expanded=(r["status"] == "failed")):
            if r.get("error"):
                st.code(r["error"][-1200:], language="text")
            if r.get("logs"):
                st.caption("Logs: " + " → ".join(r["logs"][-6:]))
            if shots:
                cols = st.columns(min(3, len(shots)))
                for idx, sp in enumerate(shots):
                    cols[idx % len(cols)].image(str(sp), caption=sp.name, use_container_width=True)
