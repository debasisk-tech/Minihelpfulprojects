"""Data validation module for the Myntra synthetic 300-bug CSV dataset."""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_CSV_PATH = PROJECT_ROOT / "data" / "raw" / "myntra_demo_bug_dataset_300.csv"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "docs" / "dataset_validation_report.md"

EXPECTED_TOTAL = 300
EXPECTED_RESOLVED = 200
EXPECTED_UNRESOLVED = 100

MANDATORY_FIELDS = ("Summary", "Description", "Issue Type", "Priority", "Status")
ALLOWED_STATUSES = {"Resolved", "New", "Open", "In Progress"}
UNRESOLVED_STATUSES = {"New", "Open", "In Progress"}
RESOLVED_REQUIRED_FIELDS = ("Resolution", "Root Cause Analysis", "Resolution Details")
DATE_FIELDS = ("Created", "Updated", "Resolved")


@dataclass
class CheckResult:
    name: str
    passed: bool
    summary: str
    details: list[str] = field(default_factory=list)


@dataclass
class ValidationReport:
    csv_path: str
    total_records: int
    resolved_records: int
    unresolved_records: int
    status_breakdown: dict[str, int]
    priority_breakdown: dict[str, int]
    checks: list[CheckResult]
    missing_by_column_all: dict[str, int]
    missing_by_column_resolved: dict[str, int]
    missing_by_column_unresolved: dict[str, int]

    @property
    def all_passed(self) -> bool:
        return all(c.passed for c in self.checks)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _is_valid_date(value: str) -> bool:
    s = value.strip()
    if not s:
        return False
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            datetime.strptime(s, fmt)
            return True
        except ValueError:
            continue
    return False


def validate_dataframe(df: pd.DataFrame, csv_path: str = "") -> ValidationReport:
    """Run all 9 validation checks on a loaded bug DataFrame."""
    df = df.fillna("").astype(str).apply(lambda col: col.str.strip())

    total = len(df)
    status_series = df["Status"] if "Status" in df.columns else pd.Series([], dtype=str)
    resolved_mask = status_series == "Resolved"
    unresolved_mask = status_series.isin(UNRESOLVED_STATUSES)

    resolved_df = df[resolved_mask]
    unresolved_df = df[unresolved_mask]

    checks: list[CheckResult] = []

    # 1. Total, resolved, and unresolved counts
    count_ok = (
        total == EXPECTED_TOTAL
        and len(resolved_df) == EXPECTED_RESOLVED
        and len(unresolved_df) == EXPECTED_UNRESOLVED
    )
    checks.append(
        CheckResult(
            name="1. Record Counts (300 total / 200 resolved / 100 unresolved)",
            passed=count_ok,
            summary=f"total={total}, resolved={len(resolved_df)}, unresolved={len(unresolved_df)}",
        )
    )

    # 2. Duplicate rows and duplicate summaries
    dup_rows = int(df.duplicated().sum())
    dup_summaries = int(df["Summary"].duplicated().sum()) if "Summary" in df.columns else 0
    dup_details: list[str] = []
    if dup_summaries > 0:
        counts = df["Summary"].value_counts()
        for text, cnt in counts[counts > 1].head(10).items():
            dup_details.append(f"Duplicate Summary ({cnt}x): {text[:100]}")
    checks.append(
        CheckResult(
            name="2. Duplicate Records & Summaries",
            passed=(dup_rows == 0 and dup_summaries == 0),
            summary=f"duplicate_rows={dup_rows}, duplicate_summaries={dup_summaries}",
            details=dup_details,
        )
    )

    # 3. Mandatory fields
    missing_mandatory: dict[str, int] = {}
    for col in MANDATORY_FIELDS:
        if col not in df.columns:
            missing_mandatory[col] = total
        else:
            cnt = int((df[col] == "").sum())
            if cnt > 0:
                missing_mandatory[col] = cnt
    checks.append(
        CheckResult(
            name="3. Mandatory Fields (Summary, Description, Issue Type, Priority, Status)",
            passed=(len(missing_mandatory) == 0),
            summary="All mandatory fields populated" if not missing_mandatory else f"Missing: {missing_mandatory}",
        )
    )

    # 4. Allowed status values
    observed_statuses = set(status_series.unique()) if "Status" in df.columns else set()
    invalid_statuses = sorted(observed_statuses - ALLOWED_STATUSES)
    checks.append(
        CheckResult(
            name="4. Allowed Status Values",
            passed=(len(invalid_statuses) == 0),
            summary=f"Statuses={dict(status_series.value_counts())}",
            details=[f"Unexpected status: {s}" for s in invalid_statuses],
        )
    )

    # 5. Resolved bugs must have Resolution, Root Cause Analysis, and Resolution Details populated
    resolved_missing: dict[str, int] = {}
    for col in RESOLVED_REQUIRED_FIELDS:
        if col not in df.columns:
            resolved_missing[col] = len(resolved_df)
        else:
            cnt = int((resolved_df[col] == "").sum())
            if cnt > 0:
                resolved_missing[col] = cnt
    checks.append(
        CheckResult(
            name="5. Resolved Bugs Have Resolution, RCA & Resolution Details",
            passed=(len(resolved_missing) == 0),
            summary=(
                f"All {len(resolved_df)} resolved bugs have complete Resolution, RCA, and Resolution Details"
                if not resolved_missing
                else f"Missing in resolved bugs: {resolved_missing}"
            ),
        )
    )

    # 6. Unresolved bugs must have blank Resolution, Root Cause Analysis, and Resolution Details
    unresolved_nonblank: dict[str, int] = {}
    for col in RESOLVED_REQUIRED_FIELDS:
        if col in df.columns:
            cnt = int((unresolved_df[col] != "").sum())
            if cnt > 0:
                unresolved_nonblank[col] = cnt
    checks.append(
        CheckResult(
            name="6. Unresolved Bugs Have Blank Resolution & RCA Fields",
            passed=(len(unresolved_nonblank) == 0),
            summary=(
                f"All {len(unresolved_df)} unresolved bugs have blank Resolution, RCA, and Resolution Details"
                if not unresolved_nonblank
                else f"Unexpected values in unresolved bugs: {unresolved_nonblank}"
            ),
        )
    )

    # 7. Missing values across all columns
    missing_all = {col: int((df[col] == "").sum()) for col in df.columns if (df[col] == "").sum() > 0}
    missing_res = {col: int((resolved_df[col] == "").sum()) for col in df.columns if (resolved_df[col] == "").sum() > 0}
    missing_unres = {col: int((unresolved_df[col] == "").sum()) for col in df.columns if (unresolved_df[col] == "").sum() > 0}
    checks.append(
        CheckResult(
            name="7. Missing Values Audit (Resolved vs. Unresolved)",
            passed=(len(missing_res) == 0),
            summary=(
                f"Resolved missing columns={len(missing_res)}, Unresolved missing columns={len(missing_unres)}"
            ),
            details=[
                f"{col}: {cnt} missing (all={missing_all.get(col, 0)})"
                for col, cnt in missing_unres.items()
            ],
        )
    )

    # 8. Date format validation
    invalid_dates: list[str] = []
    for col in ("Created", "Updated"):
        if col not in df.columns:
            invalid_dates.append(f"Missing column {col}")
        else:
            bad = [idx for idx, val in df[col].items() if not _is_valid_date(val)]
            if bad:
                invalid_dates.append(f"{col}: {len(bad)} invalid/blank dates (rows {bad[:5]})")

    if "Resolved" in df.columns:
        bad_res_dates = [idx for idx, val in resolved_df["Resolved"].items() if not _is_valid_date(val)]
        if bad_res_dates:
            invalid_dates.append(f"Resolved (on resolved bugs): {len(bad_res_dates)} invalid/blank dates")
        nonblank_unres_dates = [idx for idx, val in unresolved_df["Resolved"].items() if val != ""]
        if nonblank_unres_dates:
            invalid_dates.append(f"Resolved (on unresolved bugs): {len(nonblank_unres_dates)} unexpected dates")

    checks.append(
        CheckResult(
            name="8. Date Format Validation (Created, Updated, Resolved)",
            passed=(len(invalid_dates) == 0),
            summary="All dates match valid YYYY-MM-DD format" if not invalid_dates else "; ".join(invalid_dates),
            details=invalid_dates,
        )
    )

    status_counts = {str(k): int(v) for k, v in status_series.value_counts().items()}
    priority_counts = (
        {str(k): int(v) for k, v in df["Priority"].value_counts().items()}
        if "Priority" in df.columns
        else {}
    )

    return ValidationReport(
        csv_path=csv_path,
        total_records=total,
        resolved_records=len(resolved_df),
        unresolved_records=len(unresolved_df),
        status_breakdown=status_counts,
        priority_breakdown=priority_counts,
        checks=checks,
        missing_by_column_all=missing_all,
        missing_by_column_resolved=missing_res,
        missing_by_column_unresolved=missing_unres,
    )


def format_markdown_report(report: ValidationReport) -> str:
    """Render a human-readable Markdown validation report."""
    overall = "PASS" if report.all_passed else "FAIL"
    lines = [
        "# Dataset Validation Report",
        "",
        f"- **Dataset:** `{report.csv_path}`",
        f"- **Overall Status:** **{overall}**",
        f"- **Total Records:** `{report.total_records}` (`Resolved`: {report.resolved_records}, `Unresolved`: {report.unresolved_records})",
        f"- **Status Breakdown:** {report.status_breakdown}",
        f"- **Priority Breakdown:** {report.priority_breakdown}",
        "",
        "## Validation Checks",
        "",
        "| Check | Result | Summary |",
        "| :--- | :---: | :--- |",
    ]
    for chk in report.checks:
        badge = "PASS" if chk.passed else "FAIL"
        lines.append(f"| {chk.name} | **{badge}** | {chk.summary} |")

    lines.extend(["", "## Missing Values Breakdown", ""])
    if not report.missing_by_column_all:
        lines.append("No missing values in any column.")
    else:
        lines.append("| Column | Missing (All) | Missing (Resolved) | Missing (Unresolved) |")
        lines.append("| :--- | :---: | :---: | :---: |")
        for col, cnt in report.missing_by_column_all.items():
            res_cnt = report.missing_by_column_resolved.get(col, 0)
            unres_cnt = report.missing_by_column_unresolved.get(col, 0)
            lines.append(f"| `{col}` | {cnt} | {res_cnt} | {unres_cnt} |")

    for chk in report.checks:
        if chk.details:
            lines.extend(["", f"### Details: {chk.name}", ""])
            for d in chk.details:
                lines.append(f"- {d}")

    return "\n".join(lines) + "\n"


def validate_csv(
    csv_path: str | Path = DEFAULT_CSV_PATH,
    report_path: str | Path | None = DEFAULT_REPORT_PATH,
) -> ValidationReport:
    """Load CSV read-only, validate it, and optionally write the Markdown report."""
    src = Path(csv_path)
    df = pd.read_csv(src, dtype=str).fillna("")
    try:
        display_path = src.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        display_path = src.name
    report = validate_dataframe(df, csv_path=display_path)

    if report_path is not None:
        out = Path(report_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(format_markdown_report(report), encoding="utf-8")

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the Myntra 300-bug synthetic CSV dataset.")
    parser.add_argument("--csv", type=str, default=str(DEFAULT_CSV_PATH), help="Path to CSV file.")
    parser.add_argument("--report", type=str, default=str(DEFAULT_REPORT_PATH), help="Output Markdown report path.")
    args = parser.parse_args()

    report = validate_csv(csv_path=args.csv, report_path=args.report)
    print(f"Validation overall: {'PASS' if report.all_passed else 'FAIL'}")
    print(f"Records: total={report.total_records}, resolved={report.resolved_records}, unresolved={report.unresolved_records}")
    for chk in report.checks:
        print(f" - [{'PASS' if chk.passed else 'FAIL'}] {chk.name}: {chk.summary}")
    print(f"Report written to: {args.report}")


if __name__ == "__main__":
    main()
