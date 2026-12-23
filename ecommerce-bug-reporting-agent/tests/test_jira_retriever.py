"""Unit tests for Jira field mapping, ADF parsing, pagination, and retrieval."""
from unittest.mock import MagicMock

import pytest

from src.jira.client import JiraClient, JiraClientError
from src.jira.jira_field_mapper import adf_to_text, map_jira_issue_to_bug_ticket
from src.jira.jira_retriever import JiraRetriever, format_retrieval_report
from src.utils.config import JiraConfig


def _cfg() -> JiraConfig:
    return JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="tok",
        project_key="MYNTRASYN",
        custom_fields={
            "frequency": "customfield_10239",
            "reproducibility": "customfield_10240",
            "steps_to_reproduce": "customfield_10241",
            "expected_result": "customfield_10242",
            "actual_result": "customfield_10243",
            "root_cause": "customfield_10244",
            "resolution_details": "customfield_10245",
            "workaround": "customfield_10246",
            "rca_status": "customfield_10247",
        },
    )


def _adf(text: str) -> dict:
    return {
        "type": "doc",
        "version": 1,
        "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}],
    }


def _issue(key: str, status: str, rca: str = "", res: str = "") -> dict:
    return {
        "key": key,
        "fields": {
            "summary": f"Summary {key}",
            "description": _adf("Description\nDesc text\nEnvironment\nChrome 131"),
            "status": {"name": status},
            "priority": {"name": "High"},
            "components": [{"name": "Checkout"}],
            "created": "2026-01-01T00:00:00.000+0000",
            "updated": "2026-01-02T00:00:00.000+0000",
            "environment": None,
            "customfield_10239": "Intermittent",
            "customfield_10240": "Always",
            "customfield_10241": _adf("Step 1; Step 2"),
            "customfield_10242": _adf("Should work"),
            "customfield_10243": _adf("Fails"),
            "customfield_10244": _adf(rca) if rca else None,
            "customfield_10245": _adf(res) if res else None,
            "customfield_10246": _adf("Retry"),
            "customfield_10247": "Completed" if rca else "Pending",
        },
    }


def test_adf_to_text_and_field_mapping_handles_missing_fields():
    assert adf_to_text(None) == ""
    assert adf_to_text("plain") == "plain"
    assert adf_to_text(_adf("hello")) == "hello"

    ticket = map_jira_issue_to_bug_ticket(_issue("MYNTRASYN-1", "Done", rca="Cache bug", res="Cleared cache"), _cfg())
    assert ticket.issue_key == "MYNTRASYN-1"
    assert ticket.is_resolved is True
    assert ticket.components == ["Checkout"]
    assert ticket.environment == "Chrome 131"
    assert ticket.root_cause_analysis == "Cache bug"
    assert ticket.resolution_details == "Cleared cache"
    assert ticket.frequency == "Intermittent"


def test_jira_retriever_paginates_and_splits_resolved_unresolved():
    mock_client = MagicMock(spec=JiraClient)
    mock_client.config = _cfg()
    mock_client._request.side_effect = [
        {"issues": [_issue("MYNTRASYN-1", "Done", rca="RCA1", res="Fix1")], "nextPageToken": "tok-2"},
        {"issues": [_issue("MYNTRASYN-2", "To Do"), _issue("MYNTRASYN-3", "In Progress")]},
    ]

    result = JiraRetriever(client=mock_client, page_size=1).fetch_all_bugs()
    assert result.pages_fetched == 2
    assert len(result.all_bugs) == 3
    assert len(result.resolved_bugs) == 1
    assert len(result.unresolved_bugs) == 2

    report_md = format_retrieval_report(result)
    assert "**Total Bugs Retrieved:** `3`" in report_md
    assert "**Resolved Bugs:** `1`" in report_md
    assert "**Unresolved Bugs:** `2`" in report_md


def test_jira_retriever_propagates_api_error():
    mock_client = MagicMock(spec=JiraClient)
    mock_client.config = _cfg()
    mock_client._request.side_effect = JiraClientError("API down")
    with pytest.raises(JiraClientError):
        JiraRetriever(client=mock_client).fetch_all_bugs()
