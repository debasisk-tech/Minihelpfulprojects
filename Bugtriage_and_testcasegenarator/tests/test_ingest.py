"""Unit tests for Jira CSV ingestion mapping and idempotency."""
from unittest.mock import MagicMock

from src.jira.client import adf_to_text, parse_structured_description
from src.jira.ingest import (
    build_jira_issue_payload,
    map_jira_priority,
    normalize_labels,
    run_ingestion,
)


def test_normalize_labels_strips_spaces_and_adds_bug_tag():
    labels = normalize_labels("ui, website-testing, ui layout", "UI-001")
    assert labels == ["ui", "website-testing", "ui-layout", "bug-ui-001"]


def test_map_jira_priority():
    assert map_jira_priority("P1", "Critical") == "Highest"
    assert map_jira_priority("P1", "High") == "High"
    assert map_jira_priority("P2", "High") == "Medium"
    assert map_jira_priority("P3", "Low") == "Low"


def test_build_payload_omits_ground_truth_and_keeps_empty_headings():
    row = {
        "bug_id": "UI-001",
        "issue_type": "Bug",
        "title": "Nav bar shifted",
        "description": "Nav bar is shifted right.",
        "module": "Dashboard",
        "bug_category": "UI layout and alignment",
        "severity": "High",
        "priority": "P2",
        "status": "Closed",
        "browser": "Firefox",
        "operating_system": "macOS Sonoma",
        "screen_resolution": "1366x768",
        "environment": "QA",
        "affected_version": "Web 3.8",
        "fixed_version": float("nan"),
        "preconditions": "User is on Dashboard.",
        "steps_to_reproduce": "1. Open Dashboard.",
        "expected_result": "Aligned correctly.",
        "actual_result": "Shifted right.",
        "root_cause": "SECRET_ROOT_CAUSE_DO_NOT_LEAK",
        "resolution": "SECRET_RESOLUTION_DO_NOT_LEAK",
        "regression_required": "Yes",
        "test_cases": "SECRET_TEST_CASES_DO_NOT_LEAK",
        "labels": "ui, website-testing",
        "data_origin": "Synthetic example",
    }

    payload = build_jira_issue_payload(row, project_key="SCRUM")
    fields = payload["fields"]

    assert fields["project"] == {"key": "SCRUM"}
    assert fields["summary"] == "[UI-001] Nav bar shifted"
    assert fields["issuetype"] == {"name": "Bug"}
    assert fields["priority"] == {"name": "Medium"}
    assert "bug-ui-001" in fields["labels"]

    text = adf_to_text(fields["description"])
    assert "SECRET_ROOT_CAUSE_DO_NOT_LEAK" not in text
    assert "SECRET_RESOLUTION_DO_NOT_LEAK" not in text
    assert "SECRET_TEST_CASES_DO_NOT_LEAK" not in text

    parsed = parse_structured_description(text)
    assert parsed["fixed_version"] == "N/A"
    assert parsed["root_cause"] == ""
    assert parsed["resolution"] == ""
    assert parsed["test_cases"] == ""


def test_run_ingestion_dry_run_validates_all_200():
    summary = run_ingestion(dry_run=True, project_key="SCRUM")
    assert summary.total_selected == 200
    assert summary.created == 0
    assert summary.failed == 0


def test_run_ingestion_skips_existing_bug_tags():
    mock_client = MagicMock()
    mock_client.get_project.return_value = {"key": "SCRUM"}
    mock_client.search_jql_all.return_value = [
        {"fields": {"labels": ["ui", "bug-ui-001"]}},
    ]
    mock_client.create_issue.side_effect = [{"key": "SCRUM-10"}, {"key": "SCRUM-11"}]

    summary = run_ingestion(
        dry_run=False,
        limit=3,
        project_key="SCRUM",
        skip_existing=True,
        delay_seconds=0,
        client=mock_client,
    )

    assert summary.total_selected == 3
    assert summary.skipped == 1
    assert summary.created == 2
    assert summary.created_keys == ["SCRUM-10", "SCRUM-11"]
    assert mock_client.create_issue.call_count == 2
