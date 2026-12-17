"""Dataset loader utilities for the local UI bugs CSV dataset."""
from pathlib import Path
import pandas as pd

from src.utils.config import DEFAULT_DATASET_PATH

REQUIRED_COLUMNS = [
    "bug_id",
    "issue_type",
    "title",
    "description",
    "module",
    "bug_category",
    "severity",
    "priority",
    "status",
    "browser",
    "operating_system",
    "screen_resolution",
    "environment",
    "affected_version",
    "fixed_version",
    "preconditions",
    "steps_to_reproduce",
    "expected_result",
    "actual_result",
    "root_cause",
    "resolution",
    "regression_required",
    "test_cases",
    "labels",
    "data_origin",
]


def load_bug_dataset(csv_path: Path | str = DEFAULT_DATASET_PATH) -> pd.DataFrame:
    """Load the UI bugs CSV dataset using UTF-8 BOM handling."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    return pd.read_csv(path, encoding="utf-8-sig")


def validate_dataset_columns(df: pd.DataFrame) -> list[str]:
    """Return any required columns missing from the loaded DataFrame."""
    return [col for col in REQUIRED_COLUMNS if col not in df.columns]
