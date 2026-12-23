"""Tests for Jira ADF formatting and custom-field / fallback mapping."""
from src.jira.mapper import build_external_label, map_bug_to_jira_payload, normalize_priority
from src.tools.dataset_loader import BugRecord
from src.utils.config import JiraConfig


def test_priority_and_external_label():
    assert normalize_priority("P0") == "Highest"
    assert normalize_priority("Critical") == "Highest"
    assert normalize_priority("unknown") == "Medium"
    assert build_external_label("MYN 001") == "csv-bug-MYN-001"


def test_mapper_embeds_fields_in_adf_when_no_custom_fields():
    bug = BugRecord(
        bug_id="BUG-101",
        summary="UPI payment fails on retry",
        description="Second UPI attempt spins forever.",
        status="Resolved",
        priority="P1",
        module="Payments",
        environment="Android",
        root_cause="Stale idempotency key",
        resolution_details="Regenerate key per retry",
    )
    cfg = JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="tok",
        project_key="MYNTRA",
    )
    payload = map_bug_to_jira_payload(bug, cfg)
    fields = payload["fields"]
    assert fields["project"] == {"key": "MYNTRA"}
    assert fields["priority"] == {"name": "High"}
    assert "csv-bug-BUG-101" in fields["labels"]
    adf_text = str(fields["description"])
    assert "Stale idempotency key" in adf_text
    assert "Regenerate key per retry" in adf_text


def test_mapper_uses_configured_custom_fields():
    bug = BugRecord(
        bug_id="BUG-102",
        summary="Search filter resets",
        status="Resolved",
        root_cause="State lost on URL sync",
        resolution_details="Preserve query params",
    )
    cfg = JiraConfig(
        base_url="https://example.atlassian.net",
        email="qa@example.com",
        api_token="tok",
        project_key="MYNTRA",
        custom_fields={
            "root_cause": "customfield_10050",
            "resolution_details": "customfield_10051",
            "external_id": "customfield_10054",
        },
    )
    fields = map_bug_to_jira_payload(bug, cfg)["fields"]
    assert "State lost on URL sync" in str(fields["customfield_10050"])
    assert "Preserve query params" in str(fields["customfield_10051"])
    assert fields["customfield_10054"] == "BUG-102"
