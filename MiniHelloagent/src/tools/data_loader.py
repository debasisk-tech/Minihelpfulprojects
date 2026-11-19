"""Data loading and inspection tools for CSV files."""
from pathlib import Path
from typing import Any, BinaryIO
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

PREPACKAGED_DATASETS = {
    "Ecommerce FAQs": "ecommerce_faqs.csv",
    "Credit Card Terms": "credit_card_terms.csv",
    "Hospital Policy": "hospital_policy.csv",
    "SaaS Documentation": "saas_docs.csv",
}


def load_csv_file(file_source: str | Path | BinaryIO) -> pd.DataFrame:
    """Read a CSV from a file path or file-like buffer into a DataFrame."""
    try:
        # If it's a file-like object with seek, reset to beginning
        if hasattr(file_source, "seek"):
            file_source.seek(0)
        return pd.read_csv(file_source)
    except Exception as e:
        raise ValueError(f"Failed to read CSV: {e}") from e


def load_default_datasets() -> dict[str, pd.DataFrame]:
    """Load the 4 standard pre-packaged CSV datasets from the data/ directory."""
    loaded = {}
    for display_name, filename in PREPACKAGED_DATASETS.items():
        file_path = DATA_DIR / filename
        if file_path.exists():
            try:
                loaded[display_name] = pd.read_csv(file_path)
            except Exception as e:
                print(f"Warning: Could not load default file {filename}: {e}")
    return loaded


def get_dataset_summary(name: str, df: pd.DataFrame) -> dict[str, Any]:
    """Return key metrics and sample rows for a DataFrame."""
    return {
        "name": name,
        "rows": len(df),
        "columns": list(df.columns),
        "preview": df.head(5),
    }
