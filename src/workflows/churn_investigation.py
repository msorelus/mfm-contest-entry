"""Magentic orchestration workflow for churn risk investigation."""

import asyncio
import json
from typing import cast

from agent_framework import AgentResponseUpdate, Message, WorkflowEvent
from agent_framework.exceptions import ChatClientException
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
    """Construct the investigation task prompt for the Magentic manager.

    Pre-computes statistical analysis so ForecastAnalyst doesn't need
    function tools (avoiding conversation state corruption).
    """
    from src.tools.forecast_analysis import analyze_transaction_trends

    # Pre-compute analysis — deterministic, instant, no API calls
    analysis_json = analyze_transaction_trends(account_id)

    return f"""\
Investigate churn risk for account {account_id} ({account_name}).

This account has been flagged for significant transaction volume decline over \
the last {config.LOOKBACK_WEEKS} weeks.

PRE-COMPUTED STATISTICAL ANALYSIS (pass this verbatim to ForecastAnalyst):
{analysis_json}

Coordinate your team to:
1. Review the statistical analysis above (ForecastAnalyst) — the analysis is \
already computed; just pass the data above to ForecastAnalyst for interpretation.
2. Pull internal account context (CRMIntelligence) — use account ID {account_id}.
3. Research external factors for {account_name} (ContextResearcher).
4. Produce a comprehensive churn risk report with risk score, rationale, \
and 3 specific recommended actions (ReportGenerator).
"""


async def _handle_plan_review(
    event_data: MagenticPlanReviewRequest,
    auto_approve: bool,
) -> MagenticPlanReviewResponse:
    """Handle a plan review request: show the plan and get human feedback."""
    print(f"\n\n📋 [PLAN REVIEW] Manager's investigation plan:")
    print("-" * 50)
    print(event_data.plan.text)
    print("-" * 50)

    if event_data.current_progress is not None:
        print("\n📊 Current Progress:")
        print(json.dumps(event_data.current_progress.to_dict(), indent=2, default=str))

    if auto_approve:
        print("✅ Plan auto-approved (recording mode)\n")
        return event_data.approve()

    # Blocking input on the event loop's executor
    reply = await asyncio.get_event_loop().run_in_executor(
        None, input, "\nApprove plan? [Enter=approve / type feedback to revise]: "
    )
    if reply.strip() == "":
        print("✅ Plan approved\n")
        return event_data.approve()

    print(f"📝 Revision sent: {reply.strip()}\n")
    return event_data.revise(reply.strip())


async def run_investigation(
    client: FoundryChatClient,
    account_id: str,
    transaction_data: str,
    account_name: str,
    auto_approve_plan: bool = False,
) -> str:
    """Run a full churn risk investigation for one account.

    Uses the official plan-review loop: when the workflow pauses for
    human review (request_info event), we collect the response and
    resume with ``workflow.run(responses=...)``.

    Returns:
        The final report text from the workflow.
    """
    workflow = build_workflow(client)
    task = build_task_prompt(account_id, transaction_data, account_name)

    print("\n" + "=" * 60)
    print(f"🔍 INVESTIGATING: {account_name} ({account_id})")
    print("=" * 60 + "\n")

    pending_request: WorkflowEvent | None = None
    pending_responses: dict[str, MagenticPlanReviewResponse] | None = None
    output_event: WorkflowEvent | None = None

    # Collect all agent outputs for crash recovery
    agent_outputs: dict[str, str] = {}
    current_agent: str | None = None
    current_text: list[str] = []

    # Collect ALL streamed text for JSON recovery (independent of agent_outputs)
    all_streamed_text: list[str] = []

    while not output_event:
        # Start or resume the workflow
        if pending_responses is not None:
            stream = workflow.run(stream=True, responses=pending_responses)
        else:
            stream = workflow.run(task, stream=True)

        last_message_id: str | None = None

        try:
            async for event in stream:
                # --- Streaming agent output ---
                if event.type == "output" and isinstance(event.data, AgentResponseUpdate):
                    message_id = event.data.message_id
                    if message_id != last_message_id:
                        # Save previous agent's output
                        if current_agent and current_text:
                            agent_outputs[current_agent] = "".join(current_text)
                        if last_message_id is not None:
                            print("\n")
                        agent_name = event.executor_id or "Agent"
                        print(f"\n{agent_name}:", end=" ", flush=True)
                        last_message_id = message_id
                        current_agent = agent_name
                        current_text = []
                    text_chunk = str(event.data)
                    current_text.append(text_chunk)
                    all_streamed_text.append(text_chunk)
                    print(text_chunk, end="", flush=True)

                # --- Plan review request (pauses the workflow) ---
                elif (
                    event.type == "request_info"
                    and event.request_type is MagenticPlanReviewRequest
                ):
                    pending_request = event

                # --- Final output ---
                elif event.type == "output":
                    output_event = event

        except (ChatClientException, Exception) as exc:
            # Save whatever agent text we were collecting
            if current_agent and current_text:
                agent_outputs[current_agent] = "".join(current_text)

            print(f"\n\n⚠️  Workflow error: {type(exc).__name__}")

            if agent_outputs:
                print(f"   Recovered output from {len(agent_outputs)} agent(s): "
                      f"{', '.join(agent_outputs.keys())}")
                # Return combined partial results
                parts = []
                for agent_name, text in agent_outputs.items():
                    parts.append(f"## {agent_name}\n{text}")
                return "\n\n".join(parts)

            # Even with no agent outputs, return the error info rather than crash
            print("   No agent outputs recovered. Returning error summary.")
            return f"Investigation error: {type(exc).__name__}: {exc}"

        # After the stream ends, handle any pending plan review
        pending_responses = None
        if pending_request is not None:
            review_data = cast(MagenticPlanReviewRequest, pending_request.data)
            response = await _handle_plan_review(review_data, auto_approve_plan)
            pending_responses = {pending_request.request_id: response}
            pending_request = None

    # Save last agent output
    if current_agent and current_text:
        agent_outputs[current_agent] = "".join(current_text)

    # Extract the final report
    final_text = None
    if isinstance(output_event.data, list):
        messages = cast(list[Message], output_event.data)
        final_text = messages[-1].text if messages else None
    else:
        final_text = str(output_event.data)

    # If the workflow terminated early (max rounds/resets), use captured agent
    # outputs instead of the generic termination message.
    if final_text and "terminated" in final_text.lower() and agent_outputs:
        print(f"\n📦 Recovering output from {len(agent_outputs)} agent(s)")
        parts = []
        for name, text in agent_outputs.items():
            parts.append(f"## {name}\n{text}")
        return "\n\n".join(parts)

    # Prefer ReportGenerator's direct JSON output over the manager's prose
    # summary, since the manager tends to rewrite JSON as markdown.
    # Check agent_outputs first, then fall back to all streamed text.
    rg_output = agent_outputs.get("ReportGenerator", "")
    candidates = [rg_output, "".join(all_streamed_text)]
    print(f"\n🔍 Agent outputs captured: {list(agent_outputs.keys())}")

    for source in candidates:
        if not source or "{" not in source:
            continue
        # Strip markdown code fences if present
        import re
        fence_match = re.search(r"```(?:json)?\s*(\{.+)\s*```", source, re.DOTALL)
        search_text = fence_match.group(1) if fence_match else source
        # Find the LARGEST valid JSON object (likely the report)
        best_json = None
        brace_start = -1
        while True:
            brace_start = search_text.find("{", brace_start + 1)
            if brace_start == -1:
                break
            depth = 0
            for i in range(brace_start, len(search_text)):
                if search_text[i] == "{":
                    depth += 1
                elif search_text[i] == "}":
                    depth -= 1
                    if depth == 0:
                        candidate = search_text[brace_start : i + 1]
                        try:
                            parsed = json.loads(candidate)
                            # Only consider objects with report-like keys
                            if isinstance(parsed, dict) and "risk_score" in parsed:
                                if best_json is None or len(candidate) > len(best_json):
                                    best_json = candidate
                        except json.JSONDecodeError:
                            pass
                        break
        if best_json:
            print(f"   ✅ Extracted valid JSON report ({len(best_json)} chars)")
            return best_json

    return final_text or "No output generated."
