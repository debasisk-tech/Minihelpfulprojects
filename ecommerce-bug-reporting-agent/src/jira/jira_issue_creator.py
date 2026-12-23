"""Creates new Jira Bug tickets after explicit user confirmation and duplicate checks."""
from __future__ import annotations

import logging
import os
from typing import Any

from pydantic import BaseModel

from src.agent.bug_report_generator import StructuredBugReport
from src.jira.client import JiraClient, JiraClientError
from src.jira.jira_field_mapper import resolve_custom_field_ids
from src.jira.mapper import normalize_priority, text_to_adf

logger = logging.getLogger(__name__)


class CreatedBugResponse(BaseModel):
    """Result returned after creating (or detecting a duplicate) Jira ticket."""

    created: bool
    duplicate_found: bool = False
    issue_key: str
    issue_url: str
    status: str
    message: str


class JiraIssueCreator:
    """Safely creates new unresolved Jira Bug tickets with duplicate prevention."""

    def __init__(self, client: JiraClient | None = None) -> None:
        self.client = client or JiraClient()

    def _find_duplicate_ticket(self, report: StructuredBugReport) -> str | None:
        project_key = self.client.config.project_key
        jql = f'project = "{project_key}" AND labels = "{report.dedup_label}"'
        issues = self.client.search_by_jql(jql, max_results=1)
        if issues:
            return issues[0].get("key")
        return None

    def _build_create_payload(self, report: StructuredBugReport) -> dict[str, Any]:
        cfg = self.client.config
        cf = resolve_custom_field_ids(cfg)
        combined_env = f"{report.environment} | {report.browser_os}".strip(" |")

        desc_sections = [
            ("Description", report.description),
            ("Environment & Browser/OS", combined_env),
        ]

        fields: dict[str, Any] = {
            "project": {"key": cfg.project_key},
            "issuetype": {"name": cfg.issue_type},
            "summary": report.summary[:255],
            "description": text_to_adf(desc_sections),
            "priority": {"name": normalize_priority(report.priority)},
            "labels": sorted({report.dedup_label, "myntra", "user-reported"}),
        }

        # Populate custom fields; never assign Root Cause Analysis or Resolution Details
        if "affected_area" in cf:
            fields[cf["affected_area"]] = report.affected_area
        if "customer_impact" in cf:
            fields[cf["customer_impact"]] = report.customer_impact
        if "frequency" in cf:
            fields[cf["frequency"]] = report.frequency
        if "reproducibility" in cf:
            fields[cf["reproducibility"]] = report.reproducibility
        if "steps_to_reproduce" in cf:
            fields[cf["steps_to_reproduce"]] = text_to_adf([("", report.steps_to_reproduce)])
        if "expected_result" in cf:
            fields[cf["expected_result"]] = text_to_adf([("", report.expected_result)])
        if "actual_result" in cf:
            fields[cf["actual_result"]] = text_to_adf([("", report.actual_result)])
        if "rca_status" in cf:
            fields[cf["rca_status"]] = "Pending Analysis"

        return {"fields": fields}

    def create_bug(
        self,
        report: StructuredBugReport,
        confirmed: bool = False,
    ) -> CreatedBugResponse:
        """Create a new Jira Bug ticket only when confirmed=True and no duplicate exists."""
        if not confirmed:
            raise ValueError("Explicit user confirmation (confirmed=True) is required before creating a Jira ticket.")

        existing_key = self._find_duplicate_ticket(report)
        if existing_key:
            url = f"{self.client.config.base_url}/browse/{existing_key}"
            logger.info("Duplicate ticket prevented; returning existing key %s", existing_key)
            return CreatedBugResponse(
                created=False,
                duplicate_found=True,
                issue_key=existing_key,
                issue_url=url,
                status="Existing",
                message=f"A matching ticket ({existing_key}) already exists in Jira.",
            )

        payload = self._build_create_payload(report)
        created = self.client.create_issue(payload)
        issue_key = str(created.get("key", "")).strip()
        if not issue_key:
            raise JiraClientError("Jira did not return an issue key after creation.")

        initial_status = os.getenv("JIRA_INITIAL_STATUS", "To Do").strip() or "To Do"
        final_status = "To Do"
        if initial_status.lower() not in {"to do", "default"}:
            try:
                if self.client.transition_issue(issue_key, initial_status):
                    final_status = initial_status
            except Exception as exc:
                logger.warning("Initial status transition skipped for %s: %s", issue_key, exc)

        url = f"{self.client.config.base_url}/browse/{issue_key}"
        logger.info("Created new Jira Bug %s with RCA Status='Pending Analysis'", issue_key)
        return CreatedBugResponse(
            created=True,
            duplicate_found=False,
            issue_key=issue_key,
            issue_url=url,
            status=final_status,
            message=f"Created Jira ticket {issue_key} (RCA Status: Pending Analysis).",
        )
