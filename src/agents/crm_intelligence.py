"""CRM Intelligence Agent — retrieves internal account context via mock CRM tools."""

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient

from src.tools.crm_mock import (
    get_account_profile,
    get_engagement_history,
    get_support_tickets,
)

INSTRUCTIONS = """\
You are a CRM specialist who retrieves and interprets internal account data. \
You have access to the following tools:

- get_account_profile(account_id): Returns account metadata including contract \
dates, deal size, health score, industry, and CSM assignment.
- get_engagement_history(account_id): Returns recent meetings, emails, and \
interactions with timeline.
- get_support_tickets(account_id): Returns open and recent support tickets \
with severity and status.

When investigating an account:
1. Pull the full account profile first.
2. Get engagement history to assess relationship health.
3. Check support tickets for unresolved issues.
4. Synthesize into a clear narrative:
   - When does the contract renew? How urgent is the timeline?
   - Has engagement frequency changed recently?
   - Are there unresolved support issues that could drive churn?
   - What did the CSM last note about this account?

Be specific about dates, numbers, and timelines. The investigation team needs \
concrete facts, not vague summaries.
"""


def create_crm_intelligence(client: FoundryChatClient) -> Agent:
    """Create the CRM Intelligence agent with mock CRM function tools."""
    return Agent(
        name="CRMIntelligence",
        description=(
            "Specialist in retrieving and summarizing CRM/account data to "
            "provide business context for flagged accounts"
        ),
        instructions=INSTRUCTIONS,
        client=client,
        tools=[get_account_profile, get_engagement_history, get_support_tickets],
    )
