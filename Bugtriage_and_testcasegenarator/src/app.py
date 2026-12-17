"""Streamlit web application for AI-Powered Jira Bug Triage & Test Case Generator."""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path
from typing import Any

# Ensure project root is in sys.path so 'src' can be imported cleanly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from src.agent.triage_agent import (
    TriageAgentError,
    TriageResult,
    format_triage_markdown,
    triage_and_generate_test_cases,
)
from src.jira.client import JiraClient, JiraClientError

CATEGORY_COLORS: dict[str, tuple[str, str]] = {
    "Positive": ("#dcfce7", "#166534"),
    "Negative": ("#fee2e2", "#991b1b"),
    "Boundary": ("#fef3c7", "#92400e"),
    "Exploratory": ("#e0e7ff", "#3730a3"),
    "Regression": ("#f3e8ff", "#6b21a8"),
}

SAMPLE_TICKETS = ["UI-1", "UI-11", "UI-110", "UI-205"]


def _inject_custom_css() -> None:
    """Apply clean, modern styling for hero header, badges, and result cards."""
    st.markdown(
        """
        <style>
        .hero-banner {
            background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #0284c7 100%);
            color: #f8fafc;
            padding: 1.5rem 1.75rem;
            border-radius: 16px;
            margin-bottom: 1.25rem;
            box-shadow: 0 10px 25px rgba(15, 23, 42, 0.14);
        }
        .hero-banner h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.85rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #ffffff;
        }
        .hero-banner p {
            margin: 0;
            color: #dbeafe;
            font-size: 0.98rem;
        }
        .pill-badge {
            display: inline-block;
            padding: 0.2rem 0.65rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-right: 0.4rem;
            margin-bottom: 0.25rem;
        }
        .info-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-left: 4px solid #2563eb;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.85rem;
        }
        .hypothesis-card {
            background: #fffbeb;
            border: 1px solid #fde68a;
            border-left: 4px solid #d97706;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.85rem;
        }
        .tc-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.85rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _badge_html(text: str, bg: str = "#e2e8f0", fg: str = "#1e293b") -> str:
    safe = html.escape(text)
    return f'<span class="pill-badge" style="background:{bg};color:{fg};">{safe}</span>'


def _render_jira_ticket_panel(ticket: dict[str, Any]) -> None:
    """Render fetched Jira ticket metadata and reproduction details."""
    with st.expander(
        f"🎫 Fetched Jira Ticket: {ticket.get('key', '')} — {ticket.get('summary', '')}",
        expanded=True,
    ):
        badges = [
            _badge_html(f"Key: {ticket.get('key', 'N/A')}", "#dbeafe", "#1e40af"),
            _badge_html(f"Jira Status: {ticket.get('status', 'N/A')}", "#f1f5f9", "#334155"),
            _badge_html(f"Jira Priority: {ticket.get('priority', 'N/A')}", "#fef3c7", "#92400e"),
            _badge_html(
                f"Severity: {ticket.get('severity') or 'Not specified'}",
                "#fee2e2",
                "#991b1b",
            ),
            _badge_html(
                f"Module: {ticket.get('module') or 'Not specified'}",
                "#e0e7ff",
                "#3730a3",
            ),
        ]
        st.markdown("".join(badges), unsafe_allow_html=True)

        if ticket.get("url"):
            st.markdown(f"[Open {ticket['key']} in Jira ↗]({ticket['url']})")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Overview**")
            st.write(ticket.get("description") or "Insufficient information to determine.")
            st.markdown("**Preconditions**")
            st.write(ticket.get("preconditions") or "Insufficient information to determine.")
            st.markdown("**Environment**")
            st.write(
                f"- **Environment:** {ticket.get('environment') or 'N/A'}\n"
                f"- **Browser:** {ticket.get('browser') or 'N/A'}\n"
                f"- **OS:** {ticket.get('operating_system') or 'N/A'}\n"
                f"- **Resolution:** {ticket.get('screen_resolution') or 'N/A'}\n"
                f"- **Affected Version:** {ticket.get('affected_version') or 'N/A'}\n"
                f"- **Fixed Version:** {ticket.get('fixed_version') or 'N/A'}"
            )
        with col2:
            st.markdown("**Steps to Reproduce**")
            st.text(ticket.get("steps_to_reproduce") or "Insufficient information to determine.")
            st.markdown("**Expected Result**")
            st.write(ticket.get("expected_result") or "Insufficient information to determine.")
            st.markdown("**Actual Result**")
            st.write(ticket.get("actual_result") or "Insufficient information to determine.")


def _render_triage_tab(result: TriageResult) -> None:
    """Render Ticket Summary, Triage Report, Severity/Priority, and Root Cause."""
    st.markdown("### 1. Ticket Summary & Classification")
    ts = result.ticket_summary
    st.markdown(
        f"""
        <div class="info-card">
            <p><strong>Summary:</strong> {html.escape(ts.concise_summary)}</p>
            <p><strong>Classification:</strong> {html.escape(ts.classification)} &nbsp;|&nbsp;
               <strong>Module:</strong> {html.escape(ts.affected_module)}</p>
            <p style="margin-bottom:0;"><strong>Environment:</strong> {html.escape(ts.environment_snapshot)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### 2. AI Triage Report")
    tr = result.triage_report
    c1, c2 = st.columns(2)
    with c1:
        st.info(f"**Triage Decision:** {tr.triage_decision}\n\n{tr.triage_rationale}")
        st.write(f"**Reproducibility:** {tr.reproducibility_assessment}")
    with c2:
        st.write(f"**User Impact:** {tr.user_impact}")
        st.write(f"**Regression Risk:** {tr.regression_risk}")

    st.markdown("### 3. Recommended Severity & Priority")
    sc1, sc2 = st.columns(2)
    with sc1:
        sev = result.recommended_severity
        match_label = "Matches Jira/Ticket" if sev.matches_ticket_severity else "Updated by Triage"
        st.markdown(
            f"""
            <div class="info-card">
                <p><strong>Recommended Severity:</strong> {html.escape(sev.value)}
                <span style="color:#475569;font-size:0.85rem;">({match_label})</span></p>
                <p style="margin-bottom:0;">{html.escape(sev.justification)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with sc2:
        pri = result.recommended_priority
        match_label = "Matches Jira/Ticket" if pri.matches_ticket_priority else "Updated by Triage"
        st.markdown(
            f"""
            <div class="info-card">
                <p><strong>Recommended Priority:</strong> {html.escape(pri.value)}
                <span style="color:#475569;font-size:0.85rem;">({match_label})</span></p>
                <p style="margin-bottom:0;">{html.escape(pri.justification)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("### 4. Root Cause Hypotheses")
    if not result.root_cause_hypotheses:
        st.warning("Insufficient information to determine.")
        return

    for idx, hyp in enumerate(result.root_cause_hypotheses, start=1):
        facts_li = "".join(f"<li>{html.escape(f)}</li>" for f in hyp.supporting_facts)
        steps_li = "".join(f"<li>{html.escape(s)}</li>" for s in hyp.verification_steps)
        st.markdown(
            f"""
            <div class="hypothesis-card">
                <p><strong>Hypothesis {idx}</strong> {_badge_html(hyp.confidence, "#fef3c7", "#92400e")}</p>
                <p>{html.escape(hyp.hypothesis)}</p>
                <p><strong>Supporting Ticket Facts:</strong></p>
                <ul>{facts_li or "<li>None listed</li>"}</ul>
                <p><strong>Recommended Verification Steps:</strong></p>
                <ul style="margin-bottom:0;">{steps_li or "<li>None listed</li>"}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_test_cases_tab(result: TriageResult) -> None:
    """Render categorized generated test cases with filter controls."""
    all_categories = ["All", "Positive", "Negative", "Boundary", "Exploratory", "Regression"]
    selected_cat = st.radio(
        "Filter by Category",
        options=all_categories,
        horizontal=True,
    )

    cases = [
        tc
        for tc in result.test_cases
        if selected_cat == "All" or tc.category.lower() == selected_cat.lower()
    ]
    if not cases:
        st.info(f"No test cases generated under category '{selected_cat}'.")
        return

    for tc in cases:
        bg, fg = CATEGORY_COLORS.get(tc.category, ("#e2e8f0", "#1e293b"))
        badge = _badge_html(tc.category, bg, fg)
        steps_html = "".join(
            f"<li>{html.escape(re.sub(r'^\\d+[.)]\\s*', '', step.strip()))}</li>"
            for step in tc.steps
        )
        st.markdown(
            f"""
            <div class="tc-card">
                <p style="margin-bottom:0.4rem;">{badge} <strong>{html.escape(tc.id)} — {html.escape(tc.title)}</strong></p>
                <p style="margin-bottom:0.35rem;"><strong>Preconditions:</strong> {html.escape(tc.preconditions)}</p>
                <p style="margin-bottom:0.2rem;"><strong>Steps:</strong></p>
                <ol style="margin-top:0;margin-bottom:0.4rem;">{steps_html}</ol>
                <p style="margin-bottom:0;"><strong>Expected Result:</strong> {html.escape(tc.expected_result)}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_audit_tab(result: TriageResult) -> None:
    """Render Anti-Hallucination Audit (Verified Facts, Missing Info, Self-Validation)."""
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("#### ✅ Verified Facts (From Jira Ticket)")
        for fact in result.verified_facts:
            st.markdown(f"- {fact}")
    with col2:
        st.markdown("#### ❓ Missing / Unknown Information")
        for item in result.missing_information:
            st.markdown(f"- {item}")

    st.markdown("#### 🛡️ Self-Validation Check")
    if result.self_validation_check.passed:
        st.success("Self-validation passed: output grounded in verified ticket facts.")
    else:
        st.warning("Self-validation flagged items requiring human review.")
    for note in result.self_validation_check.notes:
        st.markdown(f"- {note}")


def _render_export_tab(ticket: dict[str, Any], result: TriageResult) -> None:
    """Render download buttons and optional Jira comment write-back."""
    md_report = format_triage_markdown(ticket, result)
    json_report = result.model_dump_json(indent=2)
    ticket_key = ticket.get("key", "ticket")

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            label="⬇️ Download Markdown Report",
            data=md_report,
            file_name=f"{ticket_key}_triage_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with c2:
        st.download_button(
            label="⬇️ Download JSON Output",
            data=json_report,
            file_name=f"{ticket_key}_triage_report.json",
            mime="application/json",
            use_container_width=True,
        )

    st.divider()
    st.markdown("#### Post Results to Jira Ticket")
    st.caption(
        "Optionally publish the generated triage report and test cases as a comment on the Jira ticket."
    )
    if st.button(f"💬 Post Comment to {ticket_key}", type="secondary"):
        try:
            client = JiraClient()
            client.add_comment(ticket_key, md_report)
            st.success(f"Posted triage report & test cases to Jira ticket {ticket_key}!")
        except JiraClientError as exc:
            st.error(f"Failed to post comment to Jira: {exc}")


def main() -> None:
    """Render the Jira Bug Triage & Test Case Generator Streamlit app."""
    st.set_page_config(
        page_title="AI-Powered Jira Bug Assistant",
        page_icon="🐞",
        layout="wide",
    )
    _inject_custom_css()

    st.markdown(
        """
        <div class="hero-banner">
            <h1>🐞 AI-Powered Jira Bug Assistant</h1>
            <p>Fetch any Jira ticket by ID → Run grounded anti-hallucination triage → Generate Positive, Negative, Boundary, Exploratory & Regression test cases.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "selected_ticket_id" not in st.session_state:
        st.session_state["selected_ticket_id"] = ""

    st.markdown("**Quick sample tickets:**")
    pill_cols = st.columns(len(SAMPLE_TICKETS))
    for col, sample_id in zip(pill_cols, SAMPLE_TICKETS):
        if col.button(sample_id, use_container_width=True):
            st.session_state["selected_ticket_id"] = sample_id

    in_col, btn_col = st.columns([4, 1])
    with in_col:
        ticket_id = st.text_input(
            "Jira Ticket ID",
            value=st.session_state["selected_ticket_id"],
            placeholder="Enter Jira key (e.g. UI-1, UI-11) or dataset bug ID (e.g. UI-105)",
            label_visibility="collapsed",
        )
    with btn_col:
        run_clicked = st.button("🚀 Fetch & Analyze", type="primary", use_container_width=True)

    with st.expander("Optional: Additional QA / Context Notes"):
        extra_context = st.text_area(
            "Extra context (only explicitly provided notes are allowed under anti-hallucination rules)",
            placeholder="e.g. Reproduced on staging build 3.8.2 with left sidebar expanded.",
            label_visibility="collapsed",
        )

    if run_clicked:
        clean_id = ticket_id.strip()
        st.session_state["selected_ticket_id"] = clean_id
        if not clean_id:
            st.warning("Please enter a Jira Ticket ID (for example `UI-1` or `UI-105`).")
        else:
            with st.status(f"Processing `{clean_id}`...", expanded=True) as status:
                try:
                    st.write("1/2 Fetching ticket details from Jira Cloud...")
                    jira_client = JiraClient()
                    ticket = jira_client.fetch_ticket(clean_id)

                    st.write("2/2 Running AI triage & test case generation...")
                    result = triage_and_generate_test_cases(
                        ticket=ticket,
                        extra_context=extra_context,
                    )
                    st.session_state["last_ticket"] = ticket
                    st.session_state["last_result"] = result
                    status.update(
                        label=f"Completed analysis for {ticket['key']}!",
                        state="complete",
                        expanded=False,
                    )
                except (JiraClientError, TriageAgentError) as exc:
                    status.update(label="Analysis failed", state="error", expanded=True)
                    st.error(str(exc))

    ticket = st.session_state.get("last_ticket")
    result: TriageResult | None = st.session_state.get("last_result")

    if ticket and result:
        _render_jira_ticket_panel(ticket)

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Jira Ticket", ticket.get("key", "N/A"))
        m2.metric("Triage Decision", result.triage_report.triage_decision)
        m3.metric("Severity", result.recommended_severity.value)
        m4.metric("Priority", result.recommended_priority.value)
        m5.metric("Test Cases", len(result.test_cases))

        tab1, tab2, tab3, tab4 = st.tabs(
            [
                "🧠 Triage & Root Cause",
                f"🧪 Test Cases ({len(result.test_cases)})",
                "🛡️ Anti-Hallucination Audit",
                "📤 Export & Jira",
            ]
        )
        with tab1:
            _render_triage_tab(result)
        with tab2:
            _render_test_cases_tab(result)
        with tab3:
            _render_audit_tab(result)
        with tab4:
            _render_export_tab(ticket, result)


if __name__ == "__main__":
    main()
