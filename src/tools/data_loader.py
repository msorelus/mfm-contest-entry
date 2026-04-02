"""Load and format transaction data for agent prompts."""

import csv
from typing import Annotated
from pathlib import Path

from src.config import DATA_DIR


def load_transaction_csv(account_id: str | None = None) -> str:
    """Load transactions.csv and return as formatted text for embedding in prompts.

    Args:
        account_id: If provided, filter to this account only.

    Returns:
        CSV data as a readable string block.
    """
    csv_path = DATA_DIR / "transactions.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Transaction data not found at {csv_path}")

    rows: list[dict] = []
    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if account_id is None or row["account_id"] == account_id:
                rows.append(row)

    if not rows:
        return f"No transaction data found for account {account_id}"

    # Format as CSV text so Code Interpreter can parse it directly
    lines = ["account_id,week_ending,transaction_count,transaction_value"]
    for row in rows:
        lines.append(
            f"{row['account_id']},{row['week_ending']},"
            f"{row['transaction_count']},{row['transaction_value']}"
        )

    return "\n".join(lines)


def get_transaction_data(
    account_id: Annotated[str, "The account ID to fetch transaction data for, e.g. ACCT-001"],
) -> str:
    """Fetch weekly transaction volume data for an account as CSV text.

    Returns CSV with columns: account_id, week_ending, transaction_count,
    transaction_value. Use this data with pandas and io.StringIO for analysis.
    """
    return load_transaction_csv(account_id)


def load_account_metadata(account_id: str) -> dict | None:
    """Load account metadata from accounts.json."""
    import json

    json_path = DATA_DIR / "accounts.json"
    if not json_path.exists():
        return None

    with open(json_path) as f:
        accounts = json.load(f)

    for account in accounts:
        if account["account_id"] == account_id:
            return account
    return None
