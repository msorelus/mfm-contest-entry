"""Tests for data loader utilities."""

from src.tools.data_loader import load_transaction_csv, load_account_metadata


def test_load_transaction_csv():
    data = load_transaction_csv("ACCT-001")
    assert "ACCT-001" in data
    assert "week_ending" in data
    assert "transaction_count" in data
    lines = data.strip().split("\n")
    # header + 26 data rows (CSV format, no separator line)
    assert len(lines) == 27


def test_load_transaction_csv_no_filter():
    data = load_transaction_csv()
    assert "ACCT-001" in data


def test_load_transaction_csv_invalid_account():
    data = load_transaction_csv("NONEXISTENT")
    assert "No transaction data" in data


def test_load_account_metadata():
    meta = load_account_metadata("ACCT-001")
    assert meta is not None
    assert meta["account_name"] == "Contoso Ltd"
    assert meta["industry"] == "Financial Services"


def test_load_account_metadata_invalid():
    meta = load_account_metadata("ACCT-999")
    assert meta is None
