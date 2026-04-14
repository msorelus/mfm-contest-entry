"""Magentic orchestration workflow for churn risk investigation."""

import asyncio
import json
import re
import time
from typing import cast

from agent_framework import AgentResponseUpdate, Message, WorkflowEvent
from agent_framework.exceptions import ChatClientException
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    GroupChatRequestSentEvent,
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
from src.console import (
    console,
    print_investigation_start,
    print_plan,
    print_agent_start,
    print_agent_done,
    print_success,
    print_warning,
    print_error,
    print_error_recovery,
    AGENT_ICONS,
)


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
    print_plan(event_data.plan.text, auto_approve)

    if auto_approve:
        return event_data.approve()

    # Blocking input on the event loop's executor
    reply = await asyncio.get_event_loop().run_in_executor(
        None, input, "\nApprove plan? [Enter=approve / type feedback to revise]: "
    )
    if reply.strip() == "":
        print_success("Plan approved")
        return event_data.approve()

    console.print(f"  [muted]📝 Revision sent:[/muted] {reply.strip()}")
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

    print_investigation_start(account_name, account_id)

    pending_request: WorkflowEvent | None = None
    pending_responses: dict[str, MagenticPlanReviewResponse] | None = None
    output_event: WorkflowEvent | None = None

    # Collect all agent outputs for crash recovery
    agent_outputs: dict[str, str] = {}
    current_agent: str | None = None
    current_text: list[str] = []
    agent_start_time: float = 0.0

    # Collect ALL streamed text for JSON recovery (independent of agent_outputs)
    all_streamed_text: list[str] = []

    # Track completed agents for the clean summary line
    completed_agents: list[tuple[str, float]] = []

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
                        # Finish previous agent
                        if current_agent and current_text:
                            agent_outputs[current_agent] = "".join(current_text)
                            elapsed = time.time() - agent_start_time
                            completed_agents.append((current_agent, elapsed))
                            # Overwrite the streaming line with a clean summary
                            console.print()
                            print_agent_done(current_agent, elapsed)

                        agent_name = event.executor_id or "Agent"
                        last_message_id = message_id
                        current_agent = agent_name
                        current_text = []
                        agent_start_time = time.time()
                        print_agent_start(agent_name)

                    text_chunk = str(event.data)
                    current_text.append(text_chunk)
                    all_streamed_text.append(text_chunk)
                    # Show a dot for each chunk to indicate progress without dumping raw text
                    console.file.write(".")
                    console.file.flush()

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
                elapsed = time.time() - agent_start_time
                completed_agents.append((current_agent, elapsed))
                console.print()
                print_agent_done(current_agent, elapsed)

            console.print()
            print_error_recovery(len(agent_outputs), list(agent_outputs.keys()))

            if agent_outputs:
                parts = []
                for agent_name_key, text in agent_outputs.items():
                    parts.append(f"## {agent_name_key}\n{text}")
                return "\n\n".join(parts)

            print_error("No agent outputs recovered. Returning error summary.")
            return f"Investigation error: {type(exc).__name__}: {exc}"

        # After the stream ends, handle any pending plan review
        pending_responses = None
        if pending_request is not None:
            review_data = cast(MagenticPlanReviewRequest, pending_request.data)
            response = await _handle_plan_review(review_data, auto_approve_plan)
            pending_responses = {pending_request.request_id: response}
            pending_request = None

    # Finish last agent
    if current_agent and current_text:
        agent_outputs[current_agent] = "".join(current_text)
        elapsed = time.time() - agent_start_time
        completed_agents.append((current_agent, elapsed))
        console.print()
        print_agent_done(current_agent, elapsed)

    console.print()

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
        print_warning(f"Recovering output from {len(agent_outputs)} agent(s)")
        parts = []
        for name, text in agent_outputs.items():
            parts.append(f"## {name}\n{text}")
        return "\n\n".join(parts)

    # Prefer ReportGenerator's direct JSON output over the manager's prose
    # summary, since the manager tends to rewrite JSON as markdown.
    rg_output = agent_outputs.get("ReportGenerator", "")
    candidates = [rg_output, "".join(all_streamed_text)]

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
                            if isinstance(parsed, dict) and "risk_score" in parsed:
                                if best_json is None or len(candidate) > len(best_json):
                                    best_json = candidate
                        except json.JSONDecodeError:
                            pass
                        break
        if best_json:
            print_success(f"Extracted structured report ({len(best_json)} chars)")
            return best_json

    return final_text or "No output generated."


# ---------------------------------------------------------------------------
# Chat UI path — new function that emits events via InvestigationHandler
# ---------------------------------------------------------------------------

def build_workflow_traced(client: FoundryChatClient, handler):
    """Build the Magentic workflow with traced CRM tools for the chat UI."""
    from src.tools.traced import make_traced_crm_tools

    forecast_agent = create_forecast_analyst(client)
    context_agent = create_context_researcher(client)
    report_agent = create_report_generator(client)
    manager_agent = create_manager(client)

    # CRM agent uses traced tools so the UI can show individual tool calls
    traced_tools = make_traced_crm_tools(handler)
    from agent_framework import Agent
    from src.agents.crm_intelligence import INSTRUCTIONS as CRM_INSTRUCTIONS

    crm_agent = Agent(
        name="CRMIntelligence",
        description=(
            "Specialist in retrieving and summarizing CRM/account data to "
            "provide business context for flagged accounts"
        ),
        instructions=CRM_INSTRUCTIONS,
        client=client,
        tools=traced_tools,
    )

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


async def run_investigation_chat(
    client: FoundryChatClient,
    account_id: str,
    transaction_data: str,
    account_name: str,
    handler,
) -> str:
    """Run a churn risk investigation with UI event callbacks.

    This is the chat-UI counterpart to run_investigation(). The orchestration
    logic is identical but events are emitted via *handler* instead of
    writing to the Rich console.

    Returns the final report text.
    """
    workflow = build_workflow_traced(client, handler)
    task = build_task_prompt(account_id, transaction_data, account_name)

    await handler.on_investigation_start(account_name, account_id)

    pending_request: WorkflowEvent | None = None
    pending_responses: dict[str, MagenticPlanReviewResponse] | None = None
    output_event: WorkflowEvent | None = None

    agent_outputs: dict[str, str] = {}
    current_agent: str | None = None
    current_text: list[str] = []
    agent_start_time: float = 0.0
    all_streamed_text: list[str] = []

    while not output_event:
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
                        # Finish previous agent
                        if current_agent and current_text:
                            agent_outputs[current_agent] = "".join(current_text)
                            elapsed = time.time() - agent_start_time
                            await handler.on_agent_done(
                                current_agent, elapsed, agent_outputs[current_agent]
                            )

                        current_agent = event.executor_id or "Agent"
                        last_message_id = message_id
                        current_text = []
                        agent_start_time = time.time()
                        await handler.on_agent_start(current_agent)

                    text_chunk = str(event.data)
                    current_text.append(text_chunk)
                    all_streamed_text.append(text_chunk)
                    if current_agent is not None:
                        await handler.on_agent_stream(current_agent, text_chunk)

                # --- Plan review request ---
                elif (
                    event.type == "request_info"
                    and event.request_type is MagenticPlanReviewRequest
                ):
                    pending_request = event

                # --- Orchestrator events (plan, progress, replan) ---
                elif event.type == "magentic_orchestrator":
                    orch_event = event.data
                    if hasattr(orch_event, 'event_type'):
                        etype = orch_event.event_type.name
                        if etype == "PROGRESS_LEDGER_UPDATED" and isinstance(
                            orch_event.content, MagenticProgressLedger
                        ):
                            ledger = orch_event.content
                            next_spk = ledger.next_speaker.answer if ledger.next_speaker else ""
                            instr = ledger.instruction_or_question.answer if ledger.instruction_or_question else ""
                            satisfied = ledger.is_request_satisfied.answer if ledger.is_request_satisfied else False
                            await handler.on_progress_update(
                                str(next_spk), str(instr), bool(satisfied)
                            )
                        elif etype == "REPLANNED" and isinstance(
                            orch_event.content, Message
                        ):
                            await handler.on_replanned(orch_event.content.text)

                # --- Agent delegation (group chat request sent) ---
                elif event.type == "group_chat" and isinstance(
                    event.data, GroupChatRequestSentEvent
                ):
                    await handler.on_agent_delegated(
                        event.data.participant_name,
                        event.data.round_index,
                        "",
                    )

                # --- Final output ---
                elif event.type == "output":
                    output_event = event

        except (ChatClientException, Exception) as exc:
            if current_agent and current_text:
                agent_outputs[current_agent] = "".join(current_text)
                elapsed = time.time() - agent_start_time
                await handler.on_agent_done(
                    current_agent, elapsed, agent_outputs[current_agent]
                )

            await handler.on_error_recovery(
                len(agent_outputs), list(agent_outputs.keys())
            )

            if agent_outputs:
                parts = []
                for name, text in agent_outputs.items():
                    parts.append(f"## {name}\n{text}")
                return "\n\n".join(parts)

            return f"Investigation error: {type(exc).__name__}: {exc}"

        # Handle pending plan review
        pending_responses = None
        if pending_request is not None:
            review_data = cast(MagenticPlanReviewRequest, pending_request.data)
            response = await handler.on_plan_review(
                review_data.plan.text, review_data
            )
            pending_responses = {pending_request.request_id: response}
            pending_request = None

    # Finish last agent
    if current_agent and current_text:
        agent_outputs[current_agent] = "".join(current_text)
        elapsed = time.time() - agent_start_time
        await handler.on_agent_done(current_agent, elapsed, agent_outputs[current_agent])

    # Extract the final report (same logic as run_investigation)
    final_text = None
    if isinstance(output_event.data, list):
        messages = cast(list[Message], output_event.data)
        final_text = messages[-1].text if messages else None
    else:
        final_text = str(output_event.data)

    if final_text and "terminated" in final_text.lower() and agent_outputs:
        parts = []
        for name, text in agent_outputs.items():
            parts.append(f"## {name}\n{text}")
        return "\n\n".join(parts)

    # Prefer ReportGenerator's JSON over manager's prose summary
    rg_output = agent_outputs.get("ReportGenerator", "")
    candidates = [rg_output, "".join(all_streamed_text)]

    for source in candidates:
        if not source or "{" not in source:
            continue

        fence_match = re.search(r"```(?:json)?\s*(\{.+)\s*```", source, re.DOTALL)
        search_text = fence_match.group(1) if fence_match else source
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
                            if isinstance(parsed, dict) and "risk_score" in parsed:
                                if best_json is None or len(candidate) > len(best_json):
                                    best_json = candidate
                        except json.JSONDecodeError:
                            pass
                        break
        if best_json:
            return best_json

    return final_text or "No output generated."
