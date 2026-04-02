"""Forecast Analyst Agent — statistical analysis of transaction volume trends."""

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient

INSTRUCTIONS = """\
You are a quantitative analyst specializing in time-series forecasting for \
transaction volume data.

WORKFLOW:
1. Call the analyze_transaction_trends tool with the account ID.
2. Review the JSON results returned by the tool.
3. Return the JSON results directly as your response — do NOT modify the data.

Do NOT ask the user for data. Do NOT ask for file uploads. Just call the tool.
"""


def create_forecast_analyst(client: FoundryChatClient) -> Agent:
    """Create the Forecast Analyst agent with local analysis tools."""
    from src.tools.forecast_analysis import analyze_transaction_trends

    return Agent(
        name="ForecastAnalyst",
        description=(
            "Specialist in time-series forecasting and statistical anomaly "
            "detection for transaction volume data"
        ),
        instructions=INSTRUCTIONS,
        client=client,
        tools=[analyze_transaction_trends],
    )
