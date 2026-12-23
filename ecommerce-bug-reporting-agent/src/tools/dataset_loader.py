"""CSV dataset loader and schema validator for the 300-bug Myntra dataset."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
from typing import Any

import pandas as pd
from pydantic import BaseModel, Field

from src.utils.config import get_dataset_path

RESOLVED_STATUSES = {"resolved", "done", "closed", "fixed"}
UNRESOLVED_STATUSES = {"new", "open", "in progress", "reopened", "to do"}

# Canonical field -> accepted CSV column aliases (case-insensitive)
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "bug_id": ("bug_id", "id", "ticket_id", "issue_id", "external_id"),
    "summary": ("summary", "title", "bug_title", "issue_summary"),
    "description": ("description", "details", "bug_description"),
    "status": ("status", "state", "bug_status"),
    "priority": ("priority", "severity"),
    "module": ("module", "component_s", "component", "feature", "area"),
    "environment": ("environment", "platform", "os", "device"),
    "steps_to_reproduce": ("steps_to_reproduce", "repro_steps", "steps"),
    "root_cause": ("root_cause", "root_cause_analysis", "rca"),
    "resolution_details": ("resolution_details", "resolution", "fix"),
    "labels": ("labels", "tags"),
    "affected_area": ("affected_area",),
    "customer_impact": ("customer_impact",),
    "frequency": ("frequency",),
    "reproducibility": ("reproducibility",),
    "expected_result": ("expected_result",),
    "actual_result": ("actual_result",),
    "workaround": ("workaround",),
    "rca_status": ("rca_status",),
    "logs_evidence": ("logs_evidence", "logs___evidence"),
    "business_impact": ("business_impact",),
    "test_data_preconditions": ("test_data_preconditions", "test_data___preconditions"),
}


class BugRecord(BaseModel):
    """Validated representation of one synthetic bug row from CSV."""

    bug_id: str
    summary: str
    description: str = ""
    status: str = "New"
    priority: str = "Medium"
    module: str = ""
    environment: str = ""
    steps_to_reproduce: str = ""
    root_cause: str = ""
    resolution_details: str = ""
    labels: list[str] = Field(default_factory=list)
    affected_area: str = ""
    customer_impact: str = ""
    frequency: str = ""
    reproducibility: str = ""
    expected_result: str = ""
    actual_result: str = ""
    workaround: str = ""
    rca_status: str = ""
    logs_evidence: str = ""
    business_impact: str = ""
    test_data_preconditions: str = ""

    @property
    def is_resolved(self) -> bool:
        return self.status.strip().lower() in RESOLVED_STATUSES


def _normalize_row(raw: dict[str, Any], index: int) -> BugRecord:
    lowered = {
        re.sub(r"[^a-z0-9]+", "_", str(k).strip().lower()).strip("_"): (
            "" if pd.isna(v) else str(v).strip()
        )
        for k, v in raw.items()
    }

    def pick(field_name: str, default: str = "") -> str:
        for alias in COLUMN_ALIASES[field_name]:
            if alias in lowered and lowered[alias]:
                return lowered[alias]
        return default

    bug_id = pick("bug_id", f"MYNTRA-{index + 1:03d}")
    summary = pick("summary")
    if not summary:
        raise ValueError(f"Row {index + 1} ({bug_id}) is missing a summary/title.")

    raw_labels = pick("labels")
    labels = [lbl.strip() for lbl in raw_labels.split(",") if lbl.strip()] if raw_labels else []

    return BugRecord(
        bug_id=bug_id,
        summary=summary,
        description=pick("description"),
        status=pick("status", "New"),
        priority=pick("priority", "Medium"),
        module=pick("module"),
        environment=pick("environment"),
        steps_to_reproduce=pick("steps_to_reproduce"),
        root_cause=pick("root_cause"),
        resolution_details=pick("resolution_details"),
        labels=labels,
        affected_area=pick("affected_area"),
        customer_impact=pick("customer_impact"),
        frequency=pick("frequency"),
        reproducibility=pick("reproducibility"),
        expected_result=pick("expected_result"),
        actual_result=pick("actual_result"),
        workaround=pick("workaround"),
        rca_status=pick("rca_status"),
        logs_evidence=pick("logs_evidence"),
        business_impact=pick("business_impact"),
        test_data_preconditions=pick("test_data_preconditions"),
    )


def load_bug_dataset(
    path: str | Path | None = None,
    status_filter: str | None = None,
) -> list[BugRecord]:
    """Load and validate bug records from CSV."""
    csv_path = get_dataset_path(path)
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Bug dataset CSV not found at {csv_path}. "
            "Place your 300-bug CSV there or set BUG_DATASET_PATH in .env."
        )

    df = pd.read_csv(csv_path, dtype=str).fillna("")
    records = [_normalize_row(row, idx) for idx, row in enumerate(df.to_dict(orient="records"))]

    if status_filter:
        target = status_filter.strip().lower()
        if target == "resolved":
            records = [r for r in records if r.is_resolved]
        elif target == "unresolved":
            records = [r for r in records if not r.is_resolved]
        else:
            records = [r for r in records if r.status.strip().lower() == target]

    return records


def summarize_dataset(records: list[BugRecord]) -> dict[str, Any]:
    """Return counts of resolved, unresolved, statuses, and modules."""
    status_counts = Counter(r.status for r in records)
    module_counts = Counter(r.module or "unspecified" for r in records)
    resolved = sum(1 for r in records if r.is_resolved)
    return {
        "total": len(records),
        "resolved": resolved,
        "unresolved": len(records) - resolved,
        "statuses": dict(status_counts),
        "modules": dict(module_counts),
    }
