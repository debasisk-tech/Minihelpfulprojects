"""Tests for loading and validating the 200 UI bugs dataset."""
from src.tools.dataset_loader import (
    REQUIRED_COLUMNS,
    load_bug_dataset,
    validate_dataset_columns,
)


def test_load_bug_dataset_has_200_rows():
    df = load_bug_dataset()
    assert len(df) == 200


def test_load_bug_dataset_has_required_columns():
    df = load_bug_dataset()
    missing = validate_dataset_columns(df)
    assert missing == []
    assert list(df.columns) == REQUIRED_COLUMNS
    assert df["bug_id"].iloc[0] == "UI-001"
