"""Generates and validates structured bug reports prior to user confirmation."""
from __future__ import annotations

import hashlib
import re

from pydantic import BaseModel, Field, field_validator


class NewBugReportInput(BaseModel):
    """Validated user input captured from the Streamlit bug reporting form."""

    summary: str = Field(..., min_length=5, max_length=250)
    description: str = Field(..., min_length=10)
    affected_area: str = Field(..., min_length=2)
    environment: str = Field(default="Production")
    browser_os: str = Field(default="Not specified")
    steps_to_reproduce: str = Field(..., min_length=5)
    expected_result: str = Field(..., min_length=3)
    actual_result: str = Field(..., min_length=3)
    frequency: str = Field(default="Intermittent")
    reproducibility: str = Field(default="Sometimes")
    customer_impact: str = Field(default="Medium")
    priority: str = Field(default="Medium")

    @field_validator(
        "summary",
        "description",
        "affected_area",
        "steps_to_reproduce",
        "expected_result",
        "actual_result",
    )
    @classmethod
    def _must_not_be_blank(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field must not be blank.")
        return cleaned


class StructuredBugReport(BaseModel):
    """Complete structured bug report shown to the user for explicit review."""

    summary: str
    description: str
    affected_area: str
    environment: str
    browser_os: str
    steps_to_reproduce: str
    expected_result: str
    actual_result: str
    frequency: str
    reproducibility: str
    customer_impact: str
    priority: str
    rca_status: str = "Pending Analysis"
    root_cause_analysis: str | None = None
    resolution_details: str | None = None
    dedup_label: str
    review_markdown: str


def build_dedup_label(summary: str, affected_area: str) -> str:
    """Create a deterministic Jira-safe label to prevent duplicate user-reported tickets."""
    norm = re.sub(r"\s+", " ", f"{summary.strip().lower()}|{affected_area.strip().lower()}")
    digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:10]
    return f"user-bug-{digest}"


def generate_structured_bug_report(data: NewBugReportInput) -> StructuredBugReport:
    """Convert validated form input into a structured bug report for user review."""
    dedup_label = build_dedup_label(data.summary, data.affected_area)
    combined_env = f"{data.environment.strip()} | {data.browser_os.strip()}".strip(" |")

    md_lines = [
        f"### {data.summary}",
        "",
        f"- **Affected Area:** {data.affected_area}",
        f"- **Priority:** {data.priority} | **Customer Impact:** {data.customer_impact}",
        f"- **Environment / Browser & OS:** {combined_env}",
        f"- **Frequency:** {data.frequency} | **Reproducibility:** {data.reproducibility}",
        "- **RCA Status:** `Pending Analysis` *(no root cause or resolution assigned)*",
        "",
        f"**Description:**\n{data.description}",
        "",
        f"**Steps to Reproduce:**\n{data.steps_to_reproduce}",
        "",
        f"**Expected Result:**\n{data.expected_result}",
        "",
        f"**Actual Result:**\n{data.actual_result}",
    ]

    return StructuredBugReport(
        summary=data.summary,
        description=data.description,
        affected_area=data.affected_area,
        environment=data.environment.strip(),
        browser_os=data.browser_os.strip(),
        steps_to_reproduce=data.steps_to_reproduce,
        expected_result=data.expected_result,
        actual_result=data.actual_result,
        frequency=data.frequency.strip(),
        reproducibility=data.reproducibility.strip(),
        customer_impact=data.customer_impact.strip(),
        priority=data.priority.strip(),
        rca_status="Pending Analysis",
        root_cause_analysis=None,
        resolution_details=None,
        dedup_label=dedup_label,
        review_markdown="\n".join(md_lines),
    )
