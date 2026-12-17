"""Unit tests for JiraClient, ADF helpers, and ticket normalization."""
from unittest.mock import MagicMock

import pytest

from src.jira.client import (
    JiraClient,
    JiraClientError,
    adf_to_text,
    build_adf_description,
    normalize_issue,
    parse_structured_description,
)
from src.utils.config import JiraConfig


def _sample_config() -> JiraConfig:
    return JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="test-token",
        project_key="SCRUM",
    )


def _mock_response(status_code: int = 200, json_data: dict | None = None, text: str = "") -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.ok = 200 <= status_code < 300
    resp.text = text or ("{}" if json_data is not None else "")
    resp.json.return_value = json_data if json_data is not None else {}
    return resp


def test_adf_round_trip_and_structured_parsing():
    adf = build_adf_description(
        metadata_fields=[
            ("Original Bug ID", "UI-001"),
            ("Module", "Dashboard"),
            ("Severity", "High"),
            ("Browser", "Firefox"),
        ],
        sections=[
            ("Overview", "Nav bar shifted right."),
            ("Steps to Reproduce", "1. Open Dashboard.\n2. Expand nav."),
            ("Root Cause", ""),
            ("Resolution", ""),
            ("Test Cases", ""),
        ],
    )
    plain = adf_to_text(adf)
    parsed = parse_structured_description(plain)

    assert parsed["original_bug_id"] == "UI-001"
    assert parsed["module"] == "Dashboard"
    assert parsed["severity"] == "High"
    assert parsed["browser"] == "Firefox"
    assert parsed["description"] == "Nav bar shifted right."
    assert "1. Open Dashboard." in parsed["steps_to_reproduce"]
    assert parsed["root_cause"] == ""
    assert parsed["resolution"] == ""
    assert parsed["test_cases"] == ""


def test_fetch_ticket_by_direct_key():
    session = MagicMock()
    session.request.return_value = _mock_response(
        200,
        {
            "id": "10001",
            "key": "SCRUM-10",
            "fields": {
                "summary": "[UI-001] Nav bar shifted",
                "issuetype": {"name": "Bug"},
                "status": {"name": "To Do"},
                "priority": {"name": "Medium"},
                "labels": ["ui", "bug-ui-001"],
                "description": build_adf_description(
                    [("Original Bug ID", "UI-001"), ("Severity", "High")],
                    [("Overview", "Nav bar shifted right.")],
                ),
                "comment": {"comments": []},
            },
        },
    )
    client = JiraClient(config=_sample_config(), session=session)
    ticket = client.fetch_ticket("scrum-10")

    assert ticket["key"] == "SCRUM-10"
    assert ticket["original_bug_id"] == "UI-001"
    assert ticket["severity"] == "High"
    assert ticket["url"] == "https://example.atlassian.net/browse/SCRUM-10"


def test_fetch_ticket_falls_back_to_bug_label_on_404():
    session = MagicMock()
    session.request.side_effect = [
        _mock_response(404, {"errorMessages": ["Issue does not exist"]}),
        _mock_response(200, {"issues": [{"id": "10042"}]}),
        _mock_response(
            200,
            {
                "id": "10042",
                "key": "SCRUM-42",
                "fields": {
                    "summary": "[UI-105] Modal clipped",
                    "issuetype": {"name": "Bug"},
                    "status": {"name": "To Do"},
                    "priority": {"name": "High"},
                    "labels": ["bug-ui-105"],
                    "description": None,
                    "comment": {"comments": []},
                },
            },
        ),
    ]
    client = JiraClient(config=_sample_config(), session=session)
    ticket = client.fetch_ticket("UI-105")

    assert ticket["key"] == "SCRUM-42"
    assert ticket["summary"] == "[UI-105] Modal clipped"


def test_fetch_ticket_not_found_raises():
    session = MagicMock()
    session.request.side_effect = [
        _mock_response(404, {"errorMessages": ["Issue does not exist"]}),
        _mock_response(200, {"issues": []}),
    ]
    client = JiraClient(config=_sample_config(), session=session)
    with pytest.raises(JiraClientError) as exc_info:
        client.fetch_ticket("UI-999")
    assert exc_info.value.status_code == 404


def test_search_jql_all_paginates():
    session = MagicMock()
    session.request.side_effect = [
        _mock_response(
            200,
            {"issues": [{"key": "SCRUM-1"}], "nextPageToken": "tok-2", "isLast": False},
        ),
        _mock_response(
            200,
            {"issues": [{"key": "SCRUM-2"}], "isLast": True},
        ),
    ]
    client = JiraClient(config=_sample_config(), session=session)
    issues = client.search_jql_all('project = "SCRUM"')
    assert [i["key"] for i in issues] == ["SCRUM-1", "SCRUM-2"]


def test_normalize_issue_parses_comments():
    raw = {
        "id": "10",
        "key": "SCRUM-1",
        "fields": {
            "summary": "Test",
            "comment": {
                "comments": [
                    {
                        "author": {"displayName": "Alice"},
                        "created": "2026-12-17T10:00:00Z",
                        "body": {
                            "type": "doc",
                            "version": 1,
                            "content": [
                                {"type": "paragraph", "content": [{"type": "text", "text": "Confirmed."}]}
                            ],
                        },
                    }
                ]
            },
        },
    }
    norm = normalize_issue(raw, base_url="https://example.atlassian.net")
    assert norm["comments"] == [
        {"author": "Alice", "created": "2026-12-17T10:00:00Z", "body": "Confirmed."}
    ]
