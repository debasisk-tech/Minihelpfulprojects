"""Tests for the 300-bug synthetic CSV validation module."""
from pathlib import Path

import pandas as pd

from src.data_processing.clean_dataset import disambiguate_summaries
from src.data_processing.prepare_jira_import import build_jira_import_dataframe
from src.data_processing.validate_dataset import (
    DEFAULT_CSV_PATH,
    format_markdown_report,
    validate_csv,
    validate_dataframe,
)


def _sample_df() -> pd.DataFrame:
    rows = []
    for i in range(200):
        rows.append(
            {
                "Issue Type": "Bug",
                "Summary": f"Resolved bug {i}",
                "Description": f"Desc {i}",
                "Status": "Resolved",
                "Priority": "P1",
                "Resolution": "Fixed",
                "Root Cause Analysis": f"RCA {i}",
                "Resolution Details": f"Fix {i}",
                "Created": "2026-01-01",
                "Updated": "2026-01-02",
                "Resolved": "2026-01-03",
            }
        )
    for i in range(100):
        status = ["New", "Open", "In Progress"][i % 3]
        rows.append(
            {
                "Issue Type": "Bug",
                "Summary": f"Unresolved bug {i}",
                "Description": f"Desc U{i}",
                "Status": status,
                "Priority": "P2",
                "Resolution": "",
                "Root Cause Analysis": "",
                "Resolution Details": "",
                "Created": "2026-02-01",
                "Updated": "2026-02-02",
                "Resolved": "",
            }
        )
    return pd.DataFrame(rows)


def test_validate_dataframe_passes_on_valid_300_dataset():
    report = validate_dataframe(_sample_df(), csv_path="sample.csv")
    assert report.all_passed is True
    assert report.total_records == 300
    assert report.resolved_records == 200
    assert report.unresolved_records == 100
    md = format_markdown_report(report)
    assert "**PASS**" in md


def test_validate_dataframe_catches_duplicates_and_bad_dates():
    df = _sample_df()
    df.loc[1, "Summary"] = df.loc[0, "Summary"]
    df.loc[2, "Created"] = "not-a-date"
    df.loc[205, "Root Cause Analysis"] = "Should be blank"
    report = validate_dataframe(df)
    assert report.all_passed is False
    failed_names = {c.name for c in report.checks if not c.passed}
    assert any("Duplicate" in n for n in failed_names)
    assert any("Unresolved Bugs" in n for n in failed_names)
    assert any("Date Format" in n for n in failed_names)


def test_validate_real_myntra_demo_dataset_if_present(tmp_path: Path):
    if not DEFAULT_CSV_PATH.exists():
        return
    report = validate_csv(DEFAULT_CSV_PATH, report_path=tmp_path / "report.md")
    assert report.total_records == 300
    assert report.resolved_records == 200
    assert report.unresolved_records == 100
    # All structural checks except duplicate summaries pass on the synthetic seed CSV
    non_dup_checks = [c for c in report.checks if not c.name.startswith("2.")]
    assert all(c.passed for c in non_dup_checks)


def test_disambiguate_summaries_makes_all_summaries_unique():
    df = _sample_df()
    df.loc[1, "Summary"] = df.loc[0, "Summary"]
    df.loc[2, "Summary"] = df.loc[0, "Summary"]
    df["Environment"] = "Chrome / Android"

    cleaned, modified = disambiguate_summaries(df)
    assert modified == 3
    assert cleaned["Summary"].duplicated().sum() == 0
    report = validate_dataframe(cleaned)
    assert report.all_passed is True


def test_build_jira_import_dataframe_preserves_rows_and_normalizes_fields():
    df = _sample_df().head(2).copy()
    df["Project Key"] = "MDEMO"
    df["Labels"] = "ecommerce,login,synthetic-data"
    out = build_jira_import_dataframe(df, project_key="MYNTRASYN")
    assert len(out) == 2
    assert list(out["Project Key"]) == ["MYNTRASYN", "MYNTRASYN"]
    assert list(out["Priority"]) == ["High", "High"]
    assert list(out["Labels"]) == ["ecommerce login synthetic-data", "ecommerce login synthetic-data"]
