"""Unit tests for bug report generation, confirmation guard, and Jira issue creation."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from src.agent.bug_report_generator import NewBugReportInput, generate_structured_bug_report
from src.api.main import app
from src.jira.client import JiraClient, JiraClientError
from src.jira.jira_issue_creator import JiraIssueCreator
from src.utils.config import JiraConfig


def _cfg() -> JiraConfig:
    return JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="tok",
        project_key="MYNTRASYN",
        custom_fields={
            "affected_area": "customfield_10237",
            "customer_impact": "customfield_10238",
            "frequency": "customfield_10239",
            "reproducibility": "customfield_10240",
            "steps_to_reproduce": "customfield_10241",
            "expected_result": "customfield_10242",
            "actual_result": "customfield_10243",
            "root_cause": "customfield_10244",
            "resolution_details": "customfield_10245",
            "rca_status": "customfield_10247",
        },
    )


def _sample_input() -> NewBugReportInput:
    return NewBugReportInput(
        summary="AR virtual try-on freezes camera on iOS",
        description="Opening AR try-on on product page freezes the camera feed.",
        affected_area="AR Try-On",
        environment="Production",
        browser_os="Safari / iOS 18",
        steps_to_reproduce="1. Open product\n2. Tap Try On",
        expected_result="Camera preview opens smoothly",
        actual_result="Camera freezes with black screen",
        frequency="Always",
        reproducibility="Always",
        customer_impact="High",
        priority="High",
    )


def test_structured_report_sets_pending_rca_and_no_resolution():
    report = generate_structured_bug_report(_sample_input())
    assert report.rca_status == "Pending Analysis"
    assert report.root_cause_analysis is None
    assert report.resolution_details is None
    assert "Pending Analysis" in report.review_markdown


def test_jira_issue_creator_requires_confirmation():
    report = generate_structured_bug_report(_sample_input())
    mock_client = MagicMock(spec=JiraClient)
    mock_client.config = _cfg()

    with pytest.raises(ValueError, match="Explicit user confirmation"):
        JiraIssueCreator(client=mock_client).create_bug(report, confirmed=False)
    mock_client.create_issue.assert_not_called()


def test_jira_issue_creator_prevents_duplicates():
    report = generate_structured_bug_report(_sample_input())
    mock_client = MagicMock(spec=JiraClient)
    mock_client.config = _cfg()
    mock_client.search_by_jql.return_value = [{"key": "MYNTRASYN-301"}]

    res = JiraIssueCreator(client=mock_client).create_bug(report, confirmed=True)
    assert res.created is False
    assert res.duplicate_found is True
    assert res.issue_key == "MYNTRASYN-301"
    mock_client.create_issue.assert_not_called()


def test_jira_issue_creator_creates_ticket_without_rca_or_resolution():
    report = generate_structured_bug_report(_sample_input())
    mock_client = MagicMock(spec=JiraClient)
    mock_client.config = _cfg()
    mock_client.search_by_jql.return_value = []
    mock_client.create_issue.return_value = {"key": "MYNTRASYN-301"}
    mock_client.transition_issue.return_value = True

    res = JiraIssueCreator(client=mock_client).create_bug(report, confirmed=True)
    assert res.created is True
    assert res.issue_key == "MYNTRASYN-301"

    sent_fields = mock_client.create_issue.call_args[0][0]["fields"]
    assert sent_fields["customfield_10247"] == "Pending Analysis"
    assert "customfield_10244" not in sent_fields
    assert "customfield_10245" not in sent_fields


def test_api_preview_and_create_endpoints():
    client = TestClient(app)
    body = _sample_input().model_dump()

    prev = client.post("/api/bugs/preview", json=body)
    assert prev.status_code == 200
    assert prev.json()["rca_status"] == "Pending Analysis"

    # Rejects unconfirmed creation
    unconf = client.post("/api/bugs/create", json={"report": body, "confirmed": False})
    assert unconf.status_code == 400

    # Handles JiraClientError gracefully
    failing_creator = MagicMock(spec=JiraIssueCreator)
    failing_creator.create_bug.side_effect = JiraClientError("Jira 503")
    with patch("src.api.bug_creation_routes.get_issue_creator", return_value=failing_creator):
        err_resp = client.post("/api/bugs/create", json={"report": body, "confirmed": True})
    assert err_resp.status_code == 502


def test_api_create_auto_indexes_new_ticket_into_vector_store():
    client = TestClient(app)
    body = _sample_input().model_dump()

    mock_jira = MagicMock(spec=JiraClient)
    mock_jira.config = _cfg()
    mock_jira.search_by_jql.return_value = []
    mock_jira.create_issue.return_value = {"key": "MYNTRASYN-302"}
    creator = JiraIssueCreator(client=mock_jira)

    mock_searcher = MagicMock()
    mock_searcher.embedder.embed_texts.return_value = [[0.1, 0.2]]

    with (
        patch("src.api.bug_creation_routes.get_issue_creator", return_value=creator),
        patch("src.api.bug_creation_routes.get_searcher", return_value=mock_searcher),
    ):
        resp = client.post("/api/bugs/create", json={"report": body, "confirmed": True})

    assert resp.status_code == 200
    assert resp.json()["issue_key"] == "MYNTRASYN-302"
    mock_searcher.vector_store.upsert_documents.assert_called_once()
