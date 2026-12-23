"""Preprocess raw bug CSV into data/processed/ with disambiguated summaries."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd

from src.data_processing.validate_dataset import validate_csv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_RAW_CSV = PROJECT_ROOT / "data" / "raw" / "myntra_demo_bug_dataset_300.csv"
DEFAULT_CLEANED_CSV = PROJECT_ROOT / "data" / "processed" / "myntra_bugs_300_cleaned.csv"


def disambiguate_summaries(df: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Append environment + occurrence index to repeated Summary values so all are unique."""
    out = df.copy()
    if "Summary" not in out.columns:
        return out, 0

    summaries = out["Summary"].fillna("").astype(str).str.strip()
    counts = Counter(summaries)
    seen: Counter[str] = Counter()
    modified = 0

    new_summaries: list[str] = []
    for idx, summary in summaries.items():
        if counts[summary] <= 1:
            new_summaries.append(summary)
            continue
        seen[summary] += 1
        env = str(out.at[idx, "Environment"]).strip() if "Environment" in out.columns else ""
        suffix = f" [{env} #{seen[summary]}]" if env else f" [#{seen[summary]}]"
        max_base = 250 - len(suffix)
        base = summary[:max_base].rstrip() if len(summary) > max_base else summary
        new_summaries.append(f"{base}{suffix}")
        modified += 1

    out["Summary"] = new_summaries
    return out, modified


def clean_bug_csv(
    raw_path: str | Path = DEFAULT_RAW_CSV,
    output_path: str | Path = DEFAULT_CLEANED_CSV,
) -> tuple[Path, int]:
    """Read raw CSV read-only, disambiguate repeated summaries, and save to processed/."""
    df = pd.read_csv(raw_path, dtype=str).fillna("")
    cleaned_df, modified = disambiguate_summaries(df)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(out, index=False, encoding="utf-8")
    return out, modified


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate cleaned 300-bug CSV with unique summaries.")
    parser.add_argument("--raw", type=str, default=str(DEFAULT_RAW_CSV), help="Input raw CSV path.")
    parser.add_argument("--out", type=str, default=str(DEFAULT_CLEANED_CSV), help="Output cleaned CSV path.")
    args = parser.parse_args()

    out_path, modified = clean_bug_csv(args.raw, args.out)
    report = validate_csv(out_path)
    print(f"Cleaned CSV written to: {out_path} (summaries disambiguated: {modified})")
    print(
        f"Validation overall: {'PASS' if report.all_passed else 'FAIL'} "
        f"(total={report.total_records}, resolved={report.resolved_records}, unresolved={report.unresolved_records})"
    )


if __name__ == "__main__":
    main()
