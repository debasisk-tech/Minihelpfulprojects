"""Colourful Streamlit frontend for the AI Bug Reporting Assistant."""
from __future__ import annotations

import html
import os

import requests
import streamlit as st

DEFAULT_API_URL = os.getenv("BUG_AGENT_API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="AI Bug Reporting Assistant",
    page_icon="🛍️",
    layout="wide",
)

CUSTOM_CSS = """
<style>
.hero-banner {
    background: linear-gradient(120deg, #ff3f6c 0%, #ff6b6b 45%, #7c3aed 100%);
    padding: 1.6rem 2rem;
    border-radius: 16px;
    color: #ffffff;
    margin-bottom: 1.4rem;
    box-shadow: 0 10px 25px rgba(255, 63, 108, 0.22);
}
.hero-banner h1 {
    margin: 0;
    font-size: 2.1rem;
    font-weight: 800;
    letter-spacing: -0.02em;
}
.hero-banner p {
    margin: 0.4rem 0 0;
    font-size: 1rem;
    opacity: 0.95;
}
.bug-card {
    border-radius: 14px;
    padding: 1.15rem 1.3rem;
    margin-bottom: 1rem;
    border: 1px solid #e2e8f0;
    background: #ffffff;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.06);
}
.bug-card.resolved { border-left: 6px solid #16a34a; }
.bug-card.unresolved { border-left: 6px solid #f59e0b; }
.badge {
    display: inline-block;
    padding: 0.2rem 0.65rem;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-right: 0.4rem;
}
.badge-key { background: #ede9fe; color: #5b21b6; }
.badge-resolved { background: #dcfce7; color: #166534; }
.badge-unresolved { background: #fef3c7; color: #92400e; }
.badge-priority { background: #fee2e2; color: #991b1b; }
.badge-score { background: #dbeafe; color: #1e40af; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

st.markdown(
    """
    <div class="hero-banner">
        <h1>🛍️ AI Bug Reporting Assistant</h1>
        <p>Describe an e-commerce issue to find similar resolved fixes, active investigations, or draft a new Jira ticket.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.caption("Educational demo using a 100% synthetic dataset (hypothetical Myntra case study; not affiliated with or representative of real Myntra systems).")

# Sidebar configuration & live backend health
with st.sidebar:
    st.header("⚙️ Connection & Filters")
    api_url = st.text_input("Backend FastAPI URL", value=DEFAULT_API_URL).rstrip("/")
    scope = st.selectbox(
        "Search Scope",
        options=["all", "resolved", "unresolved"],
        format_func=lambda s: {"all": "All Bugs", "resolved": "Resolved Bugs Only", "unresolved": "Unresolved Bugs Only"}[s],
    )
    top_k = st.slider("Max Matching Tickets", min_value=1, max_value=10, value=5)
    min_sim = st.slider("Relevance Threshold", min_value=0.10, max_value=0.80, value=0.35, step=0.05)

    try:
        health_resp = requests.get(f"{api_url}/health", timeout=3.0)
        if health_resp.ok:
            h = health_resp.json()
            st.success(f"Backend Online · {h.get('indexed_bugs', 0)} bugs indexed ({h.get('project_key')})")
        else:
            st.warning(f"Backend responded with {health_resp.status_code}")
    except Exception:
        st.error("Backend Offline — start FastAPI on port 8000.")

# Sample quick-fill prompts
st.caption("Try an example:")
ex_cols = st.columns(3)
if ex_cols[0].button("🔐 Login redirect loop", use_container_width=True):
    st.session_state["bug_query"] = "Users are intermittently redirected back to the login page after signing in with valid credentials."
if ex_cols[1].button("❤️ Wishlist items reappear", use_container_width=True):
    st.session_state["bug_query"] = "Items removed from my wishlist keep reappearing after refreshing the page."
if ex_cols[2].button("💳 UPI payment pending", use_container_width=True):
    st.session_state["bug_query"] = "UPI payment succeeds at the bank but the order stays stuck in payment pending."

problem_desc = st.text_area(
    "Describe the technical issue",
    key="bug_query",
    height=150,
    placeholder="Example: When applying a coupon code on the Myntra checkout page on Android, the discount disappears after selecting UPI payment...",
)

submit_clicked = st.button("🔍 Submit & Search Similar Jira Bugs", type="primary", use_container_width=True)

if submit_clicked:
    if not problem_desc or len(problem_desc.strip()) < 3:
        st.warning("Please enter a problem description (at least 3 characters) before submitting.")
    else:
        with st.spinner("Triaging issue with AI + searching Jira bug knowledge base..."):
            try:
                if scope == "all":
                    resp = requests.post(
                        f"{api_url}/api/bugs/triage",
                        json={
                            "description": problem_desc.strip(),
                            "top_k": top_k,
                            "resolved_threshold": min_sim,
                            "unresolved_threshold": min_sim,
                        },
                        timeout=45.0,
                    )
                    resp.raise_for_status()
                    st.session_state["last_triage"] = resp.json()
                    st.session_state["last_search"] = None
                else:
                    resp = requests.post(
                        f"{api_url}/api/bugs/search",
                        json={
                            "description": problem_desc.strip(),
                            "scope": scope,
                            "top_k": top_k,
                            "min_similarity": min_sim,
                        },
                        timeout=30.0,
                    )
                    resp.raise_for_status()
                    st.session_state["last_search"] = resp.json()
                    st.session_state["last_triage"] = None
            except Exception as exc:
                st.error(f"Failed to query backend API: {exc}")

_FIELD_LABELS = {
    "summary": "Bug Summary",
    "description": "Detailed Description",
    "affected_area": "Affected Area",
    "environment": "Environment",
    "browser_os": "Browser and Operating System",
    "steps_to_reproduce": "Steps to Reproduce",
    "expected_result": "Expected Result",
    "actual_result": "Actual Result",
    "priority": "Priority",
}


def _format_validation_error(detail: object) -> str:
    """Convert FastAPI/Pydantic 422 error lists into a user-friendly message."""
    if isinstance(detail, list):
        lines = []
        for item in detail:
            if isinstance(item, dict):
                loc = item.get("loc", [])
                field_key = str(loc[-1]) if loc else ""
                label = _FIELD_LABELS.get(field_key, field_key.replace("_", " ").title() or "Field")
                msg = str(item.get("msg", "Invalid value")).replace("String should have", "Must have")
                lines.append(f"- **{label}**: {msg}")
        if lines:
            return "Please fill in all required details to proceed:\n" + "\n".join(lines)
    return f"Please check your inputs: {detail}"


def _render_new_bug_form(api_url: str, default_desc: str, default_area: str = "Checkout", default_prio: str = "Medium") -> None:
    """Render the 12-field bug reporting form with preview + explicit confirmation."""
    st.subheader("📝 Report a New Bug")
    with st.form("new_bug_form"):
        summary = st.text_input(
            "Bug Summary *",
            value=default_desc[:120] if default_desc else "",
            placeholder="Concise summary of the issue",
        )
        description = st.text_area(
            "Detailed Description *",
            value=default_desc,
            height=100,
        )
        c1, c2, c3 = st.columns(3)
        affected_area = c1.text_input("Affected Area *", value=default_area or "General")
        environment = c2.text_input("Environment", value="Production")
        browser_os = c3.text_input("Browser and Operating System", value="Chrome 131 / Windows 11")

        steps_to_reproduce = st.text_area(
            "Steps to Reproduce *",
            placeholder="1. Open Myntra app\n2. Navigate to...\n3. Observe error",
            height=90,
        )
        c4, c5 = st.columns(2)
        expected_result = c4.text_area("Expected Result *", height=75)
        actual_result = c5.text_area("Actual Result *", height=75)

        c6, c7, c8, c9 = st.columns(4)
        frequency = c6.selectbox("Frequency", ["Always", "Intermittent", "Rare", "Once"])
        reproducibility = c7.selectbox("Reproducibility", ["Always", "Sometimes", "Unable to Reproduce"])
        customer_impact = c8.selectbox("Customer Impact", ["Critical", "High", "Medium", "Low"], index=2)
        prio_options = ["Highest", "High", "Medium", "Low", "Lowest"]
        prio_idx = prio_options.index(default_prio) if default_prio in prio_options else 2
        priority = c9.selectbox("Priority *", prio_options, index=prio_idx)

        preview_btn = st.form_submit_button("📋 Generate Structured Report for Review", use_container_width=True)

    if preview_btn:
        payload = {
            "summary": summary,
            "description": description,
            "affected_area": affected_area,
            "environment": environment,
            "browser_os": browser_os,
            "steps_to_reproduce": steps_to_reproduce,
            "expected_result": expected_result,
            "actual_result": actual_result,
            "frequency": frequency,
            "reproducibility": reproducibility,
            "customer_impact": customer_impact,
            "priority": priority,
        }
        required_keys = (
            "summary",
            "description",
            "affected_area",
            "steps_to_reproduce",
            "expected_result",
            "actual_result",
        )
        missing = [_FIELD_LABELS[k] for k in required_keys if not str(payload.get(k, "")).strip()]
        if missing:
            st.error(
                "Please fill in all required fields (*) to proceed with creating a new bug: "
                + ", ".join(f"**{name}**" for name in missing)
                + "."
            )
        else:
            try:
                r = requests.post(f"{api_url}/api/bugs/preview", json=payload, timeout=15.0)
                if not r.ok:
                    try:
                        detail = r.json().get("detail", r.text)
                    except ValueError:
                        detail = r.text
                    st.error(_format_validation_error(detail))
                else:
                    st.session_state["pending_bug_payload"] = payload
                    st.session_state["pending_bug_preview"] = r.json()
                    st.session_state.pop("created_bug_result", None)
            except Exception as exc:
                st.error(f"Failed to generate report preview: {exc}")

    preview = st.session_state.get("pending_bug_preview")
    if preview:
        st.markdown("---")
        st.markdown("#### 🔍 Review Structured Bug Report Before Submitting to Jira")
        st.markdown(preview.get("review_markdown", ""))
        confirm_chk = st.checkbox(
            "I have reviewed this bug report and confirm creating a new Jira ticket (RCA Status: Pending Analysis).",
            key="confirm_jira_create",
        )
        if st.button("✅ Confirm & Create Jira Ticket", type="primary", disabled=not confirm_chk):
            with st.spinner("Creating Jira ticket..."):
                try:
                    cr = requests.post(
                        f"{api_url}/api/bugs/create",
                        json={
                            "report": st.session_state["pending_bug_payload"],
                            "confirmed": True,
                        },
                        timeout=30.0,
                    )
                    if not cr.ok:
                        st.error(f"Jira ticket creation failed: {cr.json().get('detail', cr.text)}")
                    else:
                        st.session_state["created_bug_result"] = cr.json()
                        st.session_state.pop("pending_bug_preview", None)
                except Exception as exc:
                    st.error(f"Failed to reach backend: {exc}")

    created_res = st.session_state.get("created_bug_result")
    if created_res:
        if created_res.get("duplicate_found"):
            st.warning(
                f"Duplicate prevented! Existing Jira ticket: **{created_res.get('issue_key')}** "
                f"([Open in Jira]({created_res.get('issue_url')}))"
            )
        else:
            st.success(
                f"🎉 New Jira ticket created: **{created_res.get('issue_key')}** "
                f"(Status: `{created_res.get('status')}`, RCA Status: `Pending Analysis`) — "
                f"[View in Jira]({created_res.get('issue_url')})"
            )


triage_data = st.session_state.get("last_triage")
if triage_data:
    rec = triage_data.get("recommendation", {})
    ext = triage_data.get("extracted_problem", {})
    cat = triage_data.get("category", "")

    st.subheader(f"🤖 {rec.get('headline', cat)}")
    st.caption(
        f"**{cat}** · Area: `{ext.get('functional_area')}` · "
        f"Category: `{ext.get('problem_category')}` · "
        f"Severity: `{ext.get('possible_severity')}` · "
        f"Tokens: `{triage_data.get('llm_tokens', 0)}` · Latency: `{triage_data.get('latency_ms', 0)} ms`"
    )
    if rec.get("category", "").startswith("Category A"):
        st.success(
            f"{rec.get('explanation')}\n\n"
            f"**Confirmed RCA ({rec.get('primary_issue_key')}):** {rec.get('root_cause_analysis') or 'Not provided'}\n\n"
            f"**Confirmed Resolution:** {rec.get('resolution_details') or 'Not provided'}\n\n"
            f"**Workaround:** {rec.get('workaround') or 'Not needed'}"
        )
    elif rec.get("category", "").startswith("Category B"):
        msg = f"{rec.get('explanation')}"
        if rec.get("workaround"):
            msg += f"\n\n**Workaround:** {rec.get('workaround')}"
        st.warning(msg)
    else:
        st.info(rec.get("explanation"))

    result = {
        "matches": triage_data.get("matches", []),
        "relevant_found": not rec.get("offer_new_bug_report", False),
    }
else:
    result = st.session_state.get("last_search")
if result:
    matches = result.get("matches", [])
    relevant_found = result.get("relevant_found", False)

    if not matches or not relevant_found:
        st.warning("No sufficiently relevant existing Jira ticket was found for this problem.")
        ext_data = (triage_data or {}).get("extracted_problem", {}) if triage_data else {}
        _render_new_bug_form(
            api_url=api_url,
            default_desc=problem_desc.strip() if problem_desc else "",
            default_area=ext_data.get("functional_area", "General"),
            default_prio=ext_data.get("possible_severity", "Medium"),
        )
    else:
        st.subheader(f"Top {len(matches)} Matching Jira Tickets")
        for m in matches:
            is_res = bool(m.get("is_resolved"))
            card_cls = "resolved" if is_res else "unresolved"
            status_cls = "badge-resolved" if is_res else "badge-unresolved"
            score_pct = int(round(float(m.get("similarity_score", 0.0)) * 100))

            sim_list = m.get("similar_tickets") or []
            sim_html = ""
            if sim_list:
                preview_keys = ", ".join(html.escape(str(k)) for k in sim_list[:5])
                extra = f" (+{len(sim_list) - 5} more)" if len(sim_list) > 5 else ""
                sim_html = (
                    f"<p style='margin: 0.3rem 0 0; font-size: 0.8rem; color: #6366f1;'>"
                    f"<b>+{len(sim_list)} similar ticket(s) collapsed:</b> {preview_keys}{extra}</p>"
                )

            st.markdown(
                f"""
                <div class="bug-card {card_cls}">
                    <div>
                        <span class="badge badge-key">{html.escape(str(m.get('issue_key', '')))}</span>
                        <span class="badge {status_cls}">Status: {html.escape(str(m.get('status', '')))}</span>
                        <span class="badge badge-priority">Priority: {html.escape(str(m.get('priority', '')))}</span>
                        <span class="badge badge-score">Similarity: {float(m.get('similarity_score', 0.0)):.2f} ({score_pct}%)</span>
                    </div>
                    <h4 style="margin: 0.65rem 0 0.25rem; color: #0f172a;">{html.escape(str(m.get('summary', '')))}</h4>
                    <p style="margin: 0; font-size: 0.85rem; color: #475569;">
                        Component: <b>{html.escape(str(m.get('component') or 'Unspecified'))}</b> · Affected Area: <b>{html.escape(str(m.get('affected_area') or 'Unspecified'))}</b>
                    </p>
                    {sim_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

            if is_res:
                st.success(
                    f"**Confirmed Resolution:** {m.get('resolution_details') or 'Not provided'}\n\n"
                    f"**Root Cause:** {m.get('root_cause_analysis') or 'Not provided'}\n\n"
                    f"**Workaround:** {m.get('workaround') or 'Not needed'}"
                )
            else:
                msg = "🔎 **Still Under Investigation** — no confirmed root cause or resolution yet."
                if m.get("workaround"):
                    msg += f"\n\n**Workaround:** {m.get('workaround')}"
                st.warning(msg)

        with st.expander("➕ None of these match? Report a New Bug"):
            ext_data = (triage_data or {}).get("extracted_problem", {}) if triage_data else {}
            _render_new_bug_form(
                api_url=api_url,
                default_desc=problem_desc.strip() if problem_desc else "",
                default_area=ext_data.get("functional_area", "General"),
                default_prio=ext_data.get("possible_severity", "Medium"),
            )
