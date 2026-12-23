"""Prepare a Jira Cloud CSV import file from the raw 300-bug synthetic dataset."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pandas as pd

from src.jira.mapper import normalize_priority
from src.utils.config import get_jira_config

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_RAW_CSV = PROJECT_ROOT / "data" / "raw" / "myntra_demo_bug_dataset_300.csv"
DEFAULT_IMPORT_CSV = PROJECT_ROOT / "data" / "processed" / "jira_import.csv"

STANDARD_JIRA_COLUMNS = [
    "Project Key",
    "Issue Type",
    "Summary",
    "Description",
    "Priority",
    "Status",
    "Resolution",
    "Component/s",
    "Labels",
    "Environment",
    "Affects Version/s",
    "Fix Version/s",
    "Reporter",
    "Assignee",
    "Created",
    "Updated",
    "Resolved",
]

CUSTOM_FIELD_COLUMNS = [
    "Affected Area",
    "Customer Impact",
    "Frequency",
    "Reproducibility",
    "Steps to Reproduce",
    "Expected Result",
    "Actual Result",
    "Root Cause Analysis",
    "Resolution Details",
    "Workaround",
    "RCA Status",
    "Logs / Evidence",
    "Business Impact",
    "Test Data / Preconditions",
    "Source",
]


def _format_labels_for_jira_csv(raw_labels: str) -> str:
    """Convert comma-separated labels into Jira CSV space-separated labels."""
    parts = [p.strip().replace(" ", "-") for p in raw_labels.split(",") if p.strip()]
    return " ".join(parts)


def build_jira_import_dataframe(df: pd.DataFrame, project_key: str) -> pd.DataFrame:
    """Transform raw bug DataFrame into a Jira Cloud CSV-import-ready DataFrame."""
    out = df.fillna("").astype(str).copy()

    out["Project Key"] = project_key
    if "Priority" in out.columns:
        out["Priority"] = out["Priority"].apply(normalize_priority)
    if "Labels" in out.columns:
        out["Labels"] = out["Labels"].apply(_format_labels_for_jira_csv)

    ordered_cols = [c for c in STANDARD_JIRA_COLUMNS + CUSTOM_FIELD_COLUMNS if c in out.columns]
    extra_cols = [c for c in out.columns if c not in ordered_cols]
    return out[ordered_cols + extra_cols]


def generate_jira_import_csv(
    raw_path: str | Path = DEFAULT_RAW_CSV,
    output_path: str | Path = DEFAULT_IMPORT_CSV,
    project_key: str | None = None,
) -> tuple[Path, int]:
    """Read raw CSV read-only and write Jira-compatible CSV with RFC-4180 escaping."""
    cfg = get_jira_config()
    target_key = project_key or cfg.project_key
    df = pd.read_csv(raw_path, dtype=str).fillna("")
    import_df = build_jira_import_dataframe(df, project_key=target_key)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    import_df.to_csv(
        out,
        index=False,
        encoding="utf-8",
        quoting=csv.QUOTE_MINIMAL,
        lineterminator="\n",
    )
    return out, len(import_df)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate data/processed/jira_import.csv for Jira Cloud import.")
    parser.add_argument("--raw", type=str, default=str(DEFAULT_RAW_CSV), help="Path to raw 300-bug CSV.")
    parser.add_argument("--out", type=str, default=str(DEFAULT_IMPORT_CSV), help="Output Jira import CSV path.")
    parser.add_argument("--project-key", type=str, default=None, help="Override Jira Project Key.")
    args = parser.parse_args()

    out_path, count = generate_jira_import_csv(args.raw, args.out, project_key=args.project_key)
    print(f"Generated {out_path} with {count} records.")


if __name__ == "__main__":
    main()
