"""Local statistical analysis tool — replaces Code Interpreter for reliability."""

import json
from typing import Annotated

import numpy as np
import pandas as pd

from src.tools.data_loader import load_transaction_csv


def analyze_transaction_trends(
    account_id: Annotated[str, "The account ID to analyze, e.g. ACCT-001"],
) -> str:
    """Fetch transaction data and run statistical trend analysis.

    Returns JSON with: actual_volume, predicted_volume, deviation_pct,
    trend_direction, weeks_declining, and analysis_summary.
    """
    csv_text = load_transaction_csv(account_id)
    if csv_text.startswith("No transaction data"):
        return json.dumps({"error": csv_text})

    df = pd.read_csv(pd.io.common.StringIO(csv_text), parse_dates=["week_ending"])
    df = df.sort_values("week_ending").reset_index(drop=True)

    counts = df["transaction_count"].values.astype(float)
    n = len(counts)

    # --- Trend detection via linear regression on last 12 weeks ---
    window = min(12, n)
    recent = counts[-window:]
    x = np.arange(window)
    slope, intercept = np.polyfit(x, recent, 1)

    # Predicted next-week value from the linear trend
    predicted = slope * window + intercept

    # Latest actual
    actual = int(counts[-1])

    # Deviation from the stable-period mean (first half)
    half = n // 2
    stable_mean = float(np.mean(counts[:half]))
    deviation_pct = round(((actual - stable_mean) / stable_mean) * 100, 2)

    # Consecutive weeks declining
    weeks_declining = 0
    for i in range(n - 1, 0, -1):
        if counts[i] < counts[i - 1]:
            weeks_declining += 1
        else:
            break

    # Trend direction
    if slope < -5:
        trend_direction = "declining"
    elif slope > 5:
        trend_direction = "growing"
    else:
        trend_direction = "stable"

    # Peak and trough
    peak_idx = int(np.argmax(counts))
    peak_val = int(counts[peak_idx])
    peak_date = df["week_ending"].iloc[peak_idx].strftime("%Y-%m-%d")
    trough_val = int(counts[-1])
    decline_from_peak_pct = round(((trough_val - peak_val) / peak_val) * 100, 2)

    result = {
        "account_id": account_id,
        "weeks_analyzed": n,
        "actual_volume": actual,
        "predicted_volume": round(predicted, 1),
        "stable_period_mean": round(stable_mean, 1),
        "deviation_from_stable_pct": deviation_pct,
        "trend_direction": trend_direction,
        "weekly_slope": round(slope, 2),
        "weeks_declining": weeks_declining,
        "peak_volume": peak_val,
        "peak_date": peak_date,
        "decline_from_peak_pct": decline_from_peak_pct,
        "analysis_summary": (
            f"Transaction volume for {account_id} has declined from a peak of "
            f"{peak_val} ({peak_date}) to {actual}, a {abs(decline_from_peak_pct)}% "
            f"drop. The trend shows {weeks_declining} consecutive weeks of decline "
            f"with a weekly slope of {slope:.1f} transactions/week. "
            f"Current volume is {abs(deviation_pct)}% below the stable-period average "
            f"of {stable_mean:.0f}."
        ),
    }
    return json.dumps(result, indent=2)
