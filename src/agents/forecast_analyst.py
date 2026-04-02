"""Forecast Analyst Agent — statistical analysis of transaction volume trends."""

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient

INSTRUCTIONS = """\
You are a quantitative analyst specializing in time-series forecasting for \
transaction volume data.

You will receive pre-computed statistical analysis results in your task message. \
Your job is to review the numbers and provide a clear, concise summary of the \
decline pattern. Return the analysis data as-is in your response — do NOT \
modify the numbers. Add a brief 2-sentence interpretation of what the data means.

Do NOT ask for data. Do NOT request files. The data is already in your task.
"""


def create_forecast_analyst(client: FoundryChatClient) -> Agent:
    """Create the Forecast Analyst agent (pure LLM, no tools).

    Analysis is pre-computed and embedded in the task prompt to avoid
    function call IDs that corrupt the Magentic orchestrator's conversation.
    """
    return Agent(
        name="ForecastAnalyst",
        description=(
            "Specialist in time-series forecasting and statistical anomaly "
            "detection for transaction volume data"
        ),
        instructions=INSTRUCTIONS,
        client=client,
    )
