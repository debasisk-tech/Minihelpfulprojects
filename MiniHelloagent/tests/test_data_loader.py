"""Unit tests for CSV loading tools."""
import io
import pandas as pd
import pytest

from src.tools.data_loader import (
    load_csv_file,
    load_default_datasets,
    get_dataset_summary,
    PREPACKAGED_DATASETS,
)


def test_load_csv_from_buffer():
    csv_data = "col1,col2\nval1,10\nval2,20"
    buffer = io.StringIO(csv_data)
    df = load_csv_file(buffer)
    assert len(df) == 2
    assert list(df.columns) == ["col1", "col2"]
    assert df["col2"].tolist() == [10, 20]


def test_load_default_datasets():
    datasets = load_default_datasets()
    assert len(datasets) == len(PREPACKAGED_DATASETS)
    for name, df in datasets.items():
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0


def test_get_dataset_summary():
    df = pd.DataFrame({"a": [1, 2, 3], "b": ["x", "y", "z"]})
    summary = get_dataset_summary("TestDF", df)
    assert summary["name"] == "TestDF"
    assert summary["rows"] == 3
    assert summary["columns"] == ["a", "b"]
    assert len(summary["preview"]) == 3
