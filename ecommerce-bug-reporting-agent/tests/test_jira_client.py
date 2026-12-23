"""Tests for mocked JiraClient operations, metadata inspection, and ingestion."""
import logging
from unittest.mock import MagicMock

import pytest

from src.jira.client import JiraAuthError, JiraClient, JiraClientError, JiraNotFoundError
from src.jira.ingest import ingest_bugs
from src.tools.dataset_loader import BugRecord
from src.utils.config import JiraConfig


def _cfg() -> JiraConfig:
    return JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="super-secret-token-value",
        project_key="MYNTRASYN",
    )


def _mock_response(status_code: int, json_data=None, text: str = "", headers=None):
    resp = MagicMock()
    resp.status_code = status_code
    resp.headers = headers or {}
    if json_data is not None:
        resp.text = "ok"
        resp.json.return_value = json_data
    else:
        resp.text = text
        resp.json.return_value = {}
    return resp


def test_jira_client_requires_configuration():
    client = JiraClient(
        config=JiraConfig(
            base_url="https://your-domain.atlassian.net",
            email="your-email@example.com",
            api_token="your_jira_api_token_here",
            project_key="MYNTRASYN",
        )
    )
    with pytest.raises(JiraClientError):
        client.verify_connection()


def test_inspect_project_configuration_and_no_secret_in_logs(caplog):
    session = MagicMock()
    session.request.side_effect = [
        _mock_response(200, {"displayName": "QA Bot", "accountId": "acc-1", "active": True}),
        _mock_response(200, {"id": "10001", "key": "MYNTRASYN", "name": "Myntra Synthetic", "style": "classic", "issueTypes": [{"name": "Bug"}, {"name": "Task"}]}),
        _mock_response(200, [{"name": "High"}, {"name": "Medium"}, {"name": "Low"}]),
        _mock_response(200, [{"name": "Bug", "statuses": [{"name": "New"}, {"name": "Open"}, {"name": "In Progress"}, {"name": "Resolved"}]}]),
        _mock_response(200, [{"name": "Checkout"}, {"name": "Authentication"}]),
        _mock_response(200, [
            {"id": "summary", "name": "Summary", "custom": False},
            {"id": "customfield_10050", "name": "Root Cause Analysis", "custom": True, "schema": {"type": "string"}},
        ]),
    ]

    with caplog.at_level(logging.INFO):
        client = JiraClient(config=_cfg(), session=session)
        summary = client.inspect_project_configuration()

    assert summary["authenticated_user"]["displayName"] == "QA Bot"
    assert summary["project"]["key"] == "MYNTRASYN"
    assert summary["issue_types"] == ["Bug", "Task"]
    assert summary["priorities"] == ["High", "Medium", "Low"]
    assert summary["statuses_by_issue_type"]["Bug"] == ["New", "Open", "In Progress", "Resolved"]
    assert summary["components"] == ["Checkout", "Authentication"]
    assert summary["custom_fields"] == [{"id": "customfield_10050", "name": "Root Cause Analysis", "schema_type": "string"}]

    # Ensure credentials never appear in logs
    assert "super-secret-token-value" not in caplog.text
    assert "qa@example.com" not in caplog.text


def test_jira_client_handles_auth_and_not_found_errors():
    session = MagicMock()
    session.request.return_value = _mock_response(401, text="Unauthorized")
    client = JiraClient(config=_cfg(), session=session, max_retries=0)
    with pytest.raises(JiraAuthError):
        client.verify_connection()

    session.request.return_value = _mock_response(404, text="Not Found")
    with pytest.raises(JiraNotFoundError):
        client.get_project_details("MISSING")


def test_ingest_dry_run_builds_payloads_without_network():
    bugs = [
        BugRecord(bug_id="B-1", summary="Checkout error", status="Resolved", root_cause="Null addr", resolution_details="Validate addr"),
        BugRecord(bug_id="B-2", summary="Image zoom lag", status="Open"),
    ]
    report = ingest_bugs(bugs, config=_cfg(), dry_run=True)
    assert report.total == 2
    assert report.created == 2
    assert report.failed == 0
    assert len(report.sample_payloads) == 2


def test_ingest_skips_existing_and_transitions_new():
    bugs = [
        BugRecord(bug_id="B-1", summary="Already exists", status="Resolved"),
        BugRecord(bug_id="B-2", summary="Brand new resolved", status="Resolved"),
    ]
    mock_client = MagicMock(spec=JiraClient)
    mock_client.config = _cfg()
    mock_client.find_existing_by_external_id.side_effect = ["MYNTRASYN-1", None]
    mock_client.create_issue.return_value = {"key": "MYNTRASYN-2"}
    mock_client.transition_issue.return_value = True

    report = ingest_bugs(bugs, client=mock_client, dry_run=False, skip_existing=True)
    assert report.skipped_existing == 1
    assert report.created == 1
    assert report.transitioned == 1
    assert report.failed == 0
    mock_client.transition_issue.assert_called_once_with("MYNTRASYN-2", "Resolved")
