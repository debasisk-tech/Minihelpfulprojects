"""End-to-end scenario tests (Scenarios 1-7) using FastAPI TestClient and mocked Jira writes."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from src.agent.bug_triage_agent import BugTriageAgent
from src.agent.issue_classifier import TriageCategory
from src.api.main import app
from src.jira.client import JiraClient, JiraClientError
from src.jira.jira_issue_creator import JiraIssueCreator
from src.rag.semantic_search import BugSearchMatch, SemanticBugSearch
from src.utils.config import JiraConfig


def _mock_jira_cfg() -> JiraConfig:
    return JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="tok",
        project_key="TESTPROJ",
        custom_fields={"rca_status": "customfield_10247"},
    )


def _agent_with_matches(matches: list[BugSearchMatch]) -> BugTriageAgent:
    mock_searcher = MagicMock(spec=SemanticBugSearch)
    mock_searcher.search.return_value = matches
    return BugTriageAgent(searcher=mock_searcher, groq_client=None)


# Scenario 1: Previously resolved bug
def test_e2e_scenario_1_previously_resolved_payment_bug():
    matches = [
        BugSearchMatch(
            issue_key="MYNTRASYN-150",
            summary="Payment succeeds at the bank but the order remains in payment pending",
            status="Done",
            priority="High",
            similarity_score=0.71,
            is_resolved=True,
            component="Payments",
            root_cause_analysis="The payment callback consumer timed out before persisting the gateway transaction reference.",
            resolution_details="Added idempotent callback retry handling and reconciliation for verified gateway transactions.",
            workaround="Use the order payment-status refresh option; do not retry payment until status is refreshed.",
        )
    ]
    with patch("src.api.routes.get_triage_agent", return_value=_agent_with_matches(matches)):
        resp = TestClient(app).post(
            "/api/bugs/triage",
            json={"description": "My UPI payment succeeded at the bank but the order is still pending."},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == TriageCategory.EXISTING_RESOLVED_BUG.value
    rec = data["recommendation"]
    assert rec["primary_issue_key"] == "MYNTRASYN-150"
    assert "MYNTRASYN-150" in rec["referenced_tickets"]
    assert "timed out" in rec["root_cause_analysis"]
    assert "idempotent callback retry" in rec["resolution_details"]
    assert rec["workaround"]
    assert rec["offer_new_bug_report"] is False


# Scenario 2: Previously reported unresolved bug
def test_e2e_scenario_2_previously_reported_unresolved_bug():
    matches = [
        BugSearchMatch(
            issue_key="MYNTRASYN-236",
            summary="Items removed from wishlist reappear after the page is refreshed",
            status="Open",
            priority="Low",
            similarity_score=0.66,
            is_resolved=False,
            component="Wishlist",
            root_cause_analysis=None,
            resolution_details=None,
            workaround="Capture a HAR/network trace and retry.",
        )
    ]
    with patch("src.api.routes.get_triage_agent", return_value=_agent_with_matches(matches)):
        resp = TestClient(app).post(
            "/api/bugs/triage",
            json={"description": "Items removed from wishlist keep reappearing after refresh."},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == TriageCategory.EXISTING_UNRESOLVED_BUG.value
    rec = data["recommendation"]
    assert rec["primary_issue_key"] == "MYNTRASYN-236"
    assert rec["current_status"] == "Open"
    assert "under investigation" in rec["explanation"].lower()
    assert rec["root_cause_analysis"] is None
    assert rec["resolution_details"] is None
    assert rec["offer_new_bug_report"] is False


# Scenario 3: New bug -> form -> preview -> confirmation -> mocked Jira ticket creation
def test_e2e_scenario_3_new_bug_workflow_with_confirmation():
    client = TestClient(app)
    with patch("src.api.routes.get_triage_agent", return_value=_agent_with_matches([])):
        triage_resp = client.post(
            "/api/bugs/triage",
            json={"description": "Apple Vision Pro spatial 3D try-on crashes with Metal error 4096."},
        )
    assert triage_resp.status_code == 200
    assert triage_resp.json()["category"] == TriageCategory.NEW_OR_UNMATCHED_BUG.value
    assert triage_resp.json()["recommendation"]["offer_new_bug_report"] is True

    form_payload = {
        "summary": "Vision Pro spatial try-on crashes with Metal error 4096",
        "description": "Opening spatial 3D try-on crashes immediately.",
        "affected_area": "AR Try-On",
        "environment": "Production",
        "browser_os": "visionOS 2.0",
        "steps_to_reproduce": "1. Open product\n2. Tap 3D Try-On",
        "expected_result": "3D model renders",
        "actual_result": "Crashes with Metal error 4096",
        "frequency": "Always",
        "reproducibility": "Always",
        "customer_impact": "High",
        "priority": "High",
    }
    prev_resp = client.post("/api/bugs/preview", json=form_payload)
    assert prev_resp.status_code == 200
    assert prev_resp.json()["rca_status"] == "Pending Analysis"

    # Unconfirmed creation is blocked
    unconf = client.post("/api/bugs/create", json={"report": form_payload, "confirmed": False})
    assert unconf.status_code == 400

    # Confirmed creation calls mocked JiraClient (no production Jira write)
    mock_jira = MagicMock(spec=JiraClient)
    mock_jira.config = _mock_jira_cfg()
    mock_jira.search_by_jql.return_value = []
    mock_jira.create_issue.return_value = {"key": "TESTPROJ-301"}
    mock_jira.transition_issue.return_value = True
    creator = JiraIssueCreator(client=mock_jira)

    mock_searcher = MagicMock()
    mock_searcher.embedder.embed_texts.return_value = [[0.1, 0.2]]
    with (
        patch("src.api.bug_creation_routes.get_issue_creator", return_value=creator),
        patch("src.api.bug_creation_routes.get_searcher", return_value=mock_searcher),
    ):
        created = client.post("/api/bugs/create", json={"report": form_payload, "confirmed": True})
    assert created.status_code == 200
    assert created.json()["created"] is True
    assert created.json()["issue_key"] == "TESTPROJ-301"


# Scenario 4: Intermittent issue preserves frequency & reproducibility metadata
def test_e2e_scenario_4_intermittent_issue_preserves_metadata():
    matches = [
        BugSearchMatch(
            issue_key="MYNTRASYN-85",
            summary="Intermittent login redirect after sign-in",
            status="Done",
            priority="High",
            similarity_score=0.58,
            is_resolved=True,
            frequency="Intermittent",
            reproducibility="Sometimes",
            root_cause_analysis="Stale token in auth cache",
            resolution_details="Invalidate expired cache entries",
        )
    ]
    with patch("src.api.routes.get_triage_agent", return_value=_agent_with_matches(matches)):
        resp = TestClient(app).post(
            "/api/bugs/triage",
            json={"description": "Sometimes after logging in, it randomly sends me back to login."},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["category"] == TriageCategory.EXISTING_RESOLVED_BUG.value
    assert data["matches"][0]["frequency"] == "Intermittent"
    assert data["matches"][0]["reproducibility"] == "Sometimes"


# Scenario 5: Multiple matching bugs distinguish resolved vs unresolved & ignore weak matches
def test_e2e_scenario_5_multiple_matching_bugs_and_weak_match_guard():
    matches = [
        BugSearchMatch(
            issue_key="MYNTRASYN-150",
            summary="Payment pending after bank debit",
            status="Done",
            priority="High",
            similarity_score=0.69,
            is_resolved=True,
            root_cause_analysis="Callback timeout",
            resolution_details="Added idempotent retry",
        ),
        BugSearchMatch(
            issue_key="MYNTRASYN-234",
            summary="Payment pending on slow network",
            status="In Progress",
            priority="High",
            similarity_score=0.62,
            is_resolved=False,
        ),
        BugSearchMatch(
            issue_key="MYNTRASYN-12",
            summary="Unrelated footer link",
            status="Done",
            priority="Low",
            similarity_score=0.19,
            is_resolved=True,
        ),
    ]
    with patch("src.api.routes.get_triage_agent", return_value=_agent_with_matches(matches)):
        resp = TestClient(app).post(
            "/api/bugs/triage",
            json={"description": "Payment debited but order still pending", "resolved_threshold": 0.40},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["matches"]) == 3
    assert data["matches"][0]["is_resolved"] is True
    assert data["matches"][1]["is_resolved"] is False
    # Weak match (0.19) must not be included in referenced_tickets
    assert "MYNTRASYN-12" not in data["recommendation"]["referenced_tickets"]


# Scenario 6: Jira API unavailable during creation
def test_e2e_scenario_6_jira_api_unavailable():
    client = TestClient(app)
    form_payload = {
        "summary": "Checkout button disabled on Safari",
        "description": "Proceed to pay stays disabled after selecting COD.",
        "affected_area": "Checkout",
        "steps_to_reproduce": "1. Add item\n2. Select COD",
        "expected_result": "Button enabled",
        "actual_result": "Button disabled",
    }
    failing_creator = MagicMock(spec=JiraIssueCreator)
    failing_creator.create_bug.side_effect = JiraClientError("Jira Cloud unreachable (503)")
    with patch("src.api.bug_creation_routes.get_issue_creator", return_value=failing_creator):
        resp = client.post("/api/bugs/create", json={"report": form_payload, "confirmed": True})
    assert resp.status_code == 502
    assert "Jira API error" in resp.json()["detail"]


# Scenario 7: Empty or incomplete user description
def test_e2e_scenario_7_empty_or_incomplete_description():
    client = TestClient(app)
    empty_triage = client.post("/api/bugs/triage", json={"description": ""})
    assert empty_triage.status_code == 422

    short_triage = client.post("/api/bugs/triage", json={"description": "hi"})
    assert short_triage.status_code == 422

    incomplete_form = client.post("/api/bugs/preview", json={"summary": "Bug", "description": "short"})
    assert incomplete_form.status_code == 422
