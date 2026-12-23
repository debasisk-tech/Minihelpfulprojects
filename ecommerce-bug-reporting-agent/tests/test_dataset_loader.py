"""Tests for CSV bug dataset loading, column aliases, and filtering."""
from pathlib import Path

import pytest

from src.tools.dataset_loader import load_bug_dataset, summarize_dataset


def test_load_bug_dataset_parses_aliases_and_filters(tmp_path: Path):
    csv_file = tmp_path / "bugs.csv"
    csv_file.write_text(
        "id,title,details,bug_status,severity,component,platform,rca,fix,tags\n"
        'BUG-001,"Cart total wrong","Coupon discount not applied",Resolved,P1,Cart,Android,"Rounding bug","Use Decimal","checkout,coupon"\n'
        'BUG-002,"OTP timeout","Login OTP delayed",In Progress,High,Auth,iOS,"","","login"\n'
        'BUG-003,"Wishlist crash","Crash on empty wishlist",New,Low,Wishlist,Web,"","",""\n',
        encoding="utf-8",
    )

    all_bugs = load_bug_dataset(csv_file)
    assert len(all_bugs) == 3
    assert all_bugs[0].is_resolved is True
    assert all_bugs[0].root_cause == "Rounding bug"
    assert all_bugs[0].labels == ["checkout", "coupon"]

    resolved = load_bug_dataset(csv_file, status_filter="resolved")
    unresolved = load_bug_dataset(csv_file, status_filter="unresolved")
    assert len(resolved) == 1
    assert len(unresolved) == 2

    summary = summarize_dataset(all_bugs)
    assert summary["total"] == 3
    assert summary["resolved"] == 1
    assert summary["unresolved"] == 2


def test_load_bug_dataset_missing_file_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        load_bug_dataset(tmp_path / "missing.csv")
