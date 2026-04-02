"""Magentic orchestration workflow for churn risk investigation."""

import json
from typing import cast

from agent_framework import Agent, AgentResponseUpdate, Message, WorkflowEvent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    MagenticBuilder,
    MagenticPlanReviewRequest,
    MagenticPlanReviewResponse,
    MagenticProgressLedger,
)

from src import config
from src.agents.forecast_analyst import create_forecast_analyst
from src.agents.crm_intelligence import create_crm_intelligence
from src.agents.context_researcher import create_context_researcher
from src.agents.report_generator import create_report_generator
from src.agents.manager import create_manager


def build_workflow(client: FoundryChatClient):
    """Build the Magentic orchestration workflow with all agents."""
    forecast_agent = create_forecast_analyst(client)
    crm_agent = create_crm_intelligence(client)
    context_agent = create_context_researcher(client)
    report_agent = create_report_generator(client)
    manager_agent = create_manager(client)

    workflow = MagenticBuilder(
        participants=[forecast_agent, crm_agent, context_agent, report_agent],
        intermediate_outputs=True,
        enable_plan_review=True,
        manager_agent=manager_agent,
        max_round_count=config.MAX_ROUND_COUNT,
        max_stall_count=config.MAX_STALL_COUNT,
        max_reset_count=config.MAX_RESET_COUNT,
    ).build()

    return workflow


def build_task_prompt(account_id: str, transaction_data: str, account_name: str) -> str:
    """Construct the investigation task prompt for the Magentic manager."""
    return f"""\
Investigate churn risk for account {account_id} ({account_name}).

Transaction volume data (weekly, last {config.LOOKBACK_WEEKS} weeks):

{transaction_data}

This account has been flagged for significant transaction volume decline.
Coordinate your team to:
1. Statistically analyze the transaction volume decline (ForecastAnalyst) — \
provide the data above for analysis.
2. Pull internal account context (CRMIntelligence) — use account ID {account_id}.
3. Research external factors for {account_name} (ContextResearcher).
4. Produce a comprehensive churn risk report with risk score, rationale, \
and 3 specific recommended actions (ReportGenerator).
"""


async def run_investigation(
    client: FoundryChatClient,
    account_id: str,
    transaction_data: str,
    account_name: str,
    auto_approve_plan: bool = False,
) -> str:
    """Run a full churn risk investigation for one account.

    Args:
        client: FoundryChatClient instance.
        account_id: Account to investigate.
        transaction_data: Formatted transaction data string.
        account_name: Human-readable account name.
        auto_approve_plan: If True, auto-approve plan review (for recording).

    Returns:
        The final report text from the workflow.
    """
    workflow = build_workflow(client)
    task = build_task_prompt(account_id, transaction_data, account_name)

    last_message_id: str | None = None
    output_event: WorkflowEvent | None = None

    print("\n" + "=" * 60)
    print(f"🔍 INVESTIGATING: {account_name} ({account_id})")
    print("=" * 60 + "\n")

    async for event in workflow.run(task, stream=True):
        # --- Streaming agent output ---
        if event.type == "output" and isinstance(event.data, AgentResponseUpdate):
            message_id = event.data.message_id
            if message_id != last_message_id:
                if last_message_id is not None:
                    print("\n")
                print(f"🤖 {event.executor_id}:", end=" ", flush=True)
                last_message_id = message_id
            print(event.data, end="", flush=True)

        # --- Magentic orchestrator events (plan review, progress) ---
        elif event.type == "magentic_orchestrator":
            if isinstance(event.data.content, Message):
                print(f"\n\n📋 [PLAN REVIEW] Manager's investigation plan:")
                print("-" * 40)
                print(event.data.content.text)
                print("-" * 40)

                if auto_approve_plan:
                    print("✅ Plan auto-approved (recording mode)\n")
                else:
                    user_input = input(
                        "\nApprove plan? [yes/edit/reject] (default: yes): "
                    ).strip().lower()
                    if user_input in ("", "yes", "y"):
                        print("✅ Plan approved\n")
                    else:
                        print(f"📝 Feedback noted: {user_input}\n")

            elif isinstance(event.data.content, MagenticProgressLedger):
                ledger = event.data.content.to_dict()
                print(f"\n📊 [PROGRESS UPDATE]")
                print(json.dumps(ledger, indent=2, default=str))

        # --- Final output capture ---
        elif event.type == "output":
            output_event = event

    # Extract the final report
    if output_event is None:
        return "⚠️ Investigation completed but no final output was produced."

    output_messages = cast(list[Message], output_event.data)
    return output_messages[-1].text if output_messages else "No output generated."
