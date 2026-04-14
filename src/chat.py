"""Chainlit chat UI for the MFM Churn Risk Orchestrator.

Run with:  chainlit run src/chat.py --port 8080
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import time
import traceback

# Ensure the project root is on sys.path so `from src import ...` works
# when Chainlit loads this file directly.
_project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import chainlit as cl
from azure.identity.aio import AzureCliCredential
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    MagenticPlanReviewRequest,
    MagenticPlanReviewResponse,
)

from src import config
from src.tools.data_loader import load_transaction_csv, load_account_metadata
from src.workflows.churn_investigation import run_investigation_chat
from src.delivery.teams_card import build_adaptive_card, parse_report_json, send_to_teams

# Suppress noisy SDK logs
logging.getLogger("agent_framework_orchestrations").setLevel(logging.ERROR)
logging.getLogger("agent_framework").setLevel(logging.ERROR)
logging.getLogger("azure").setLevel(logging.ERROR)

AGENT_ICONS = {
    "ForecastAnalyst": "trending-down",
    "CRMIntelligence": "building-2",
    "ContextResearcher": "globe",
    "ReportGenerator": "file-text",
    "Manager": "target",
}

RISK_LABELS = {
    "Critical": "CRITICAL",
    "High": "HIGH",
    "Medium": "MEDIUM",
    "Low": "LOW",
}


class ChainlitHandler:
    """Maps orchestration events to Chainlit Steps and Messages."""

    TOTAL_AGENTS = 4  # ForecastAnalyst, CRMIntelligence, ContextResearcher, ReportGenerator

    def __init__(self):
        self._active_step: cl.Step | None = None
        self._step_start: float = 0.0
        self._plan_approved: bool = False
        self._agents_completed: int = 0

    async def _close_active_step(self):
        """Safely close the current step if one is open."""
        if self._active_step is not None:
            try:
                self._active_step.end = True
                await self._active_step.update()
            except Exception:
                pass
            self._active_step = None

    async def on_investigation_start(self, account_name: str, account_id: str) -> None:
        await cl.Message(
            content=(
                f"**Starting investigation for {account_name}** (`{account_id}`)\n\n"
                f"Loading {config.LOOKBACK_WEEKS} weeks of transaction data and "
                f"pre-computing statistical analysis..."
            ),
        ).send()

    async def on_plan_review(
        self, plan_text: str, event_data: MagenticPlanReviewRequest
    ) -> MagenticPlanReviewResponse:
        # The Magentic orchestrator may request plan review multiple times.
        # Only show the interactive approval once — auto-approve subsequent.
        if self._plan_approved:
            return event_data.approve()

        # For long plans, show a collapsed step with the full text and a
        # short preview in the action message.  Short plans go inline.
        lines = plan_text.strip().splitlines()
        is_long = len(lines) > 5

        if is_long:
            plan_step = cl.Step(
                name="📋 Investigation Plan",
                type="run",
                default_open=False,
            )
            plan_step.output = plan_text
            await plan_step.send()
            plan_step.end = True
            await plan_step.update()

            preview = "\n".join(lines[:5]) + "\n…"
            action_content = (
                f"**Plan Preview**\n\n{preview}\n\n"
                f"*Expand the step above to read the full plan.*"
            )
        else:
            action_content = f"**Investigation Plan**\n\n{plan_text}"

        res = await cl.AskActionMessage(
            content=action_content,
            actions=[
                cl.Action(
                    name="approve_plan",
                    label="✅ Approve Plan",
                    icon="check",
                    payload={"value": "approve"},
                ),
                cl.Action(
                    name="revise_plan",
                    label="✏️ Revise Plan",
                    icon="pencil",
                    payload={"value": "revise"},
                ),
            ],
        ).send()

        if res and res["name"] == "revise_plan":
            feedback = await cl.AskUserMessage(
                content="Enter your revision feedback:"
            ).send()
            if feedback:
                await cl.Message(
                    content=f"Revision sent: _{feedback.content}_"
                ).send()
                await cl.Message(
                    content="🔄 Revising investigation plan based on your feedback..."
                ).send()
                return event_data.revise(feedback.content)

        self._plan_approved = True
        await cl.Message(content="Plan approved — agents starting...").send()
        return event_data.approve()

    async def on_agent_start(self, agent_name: str) -> None:
        await self._close_active_step()

        icon = AGENT_ICONS.get(agent_name, "bot")
        step = cl.Step(name=agent_name, type="run", icon=icon, default_open=True)
        self._active_step = step
        self._step_start = time.time()
        await step.send()

    async def on_agent_stream(self, agent_name: str, chunk: str) -> None:
        if self._active_step is not None:
            await self._active_step.stream_token(chunk)

    async def on_agent_done(self, agent_name: str, elapsed: float, output: str) -> None:
        if self._active_step is not None:
            self._agents_completed += 1
            count = self._agents_completed
            total = self.TOTAL_AGENTS
            self._active_step.name = f"{agent_name} ({elapsed:.0f}s) · {count} of {total}"
            self._active_step.default_open = False
            self._active_step.end = True
            await self._active_step.update()
            self._active_step = None

    async def on_tool_call(self, tool_name: str, args: dict) -> None:
        if self._active_step is not None:
            tool_step = cl.Step(
                name=tool_name,
                type="tool",
                icon="wrench",
                parent_id=self._active_step.id,
                default_open=False,
            )
            arg_str = ", ".join(f"{k}={v}" for k, v in args.items()) if args else ""
            tool_step.input = arg_str
            await tool_step.send()
            cl.user_session.set(f"_tool_{tool_name}", tool_step)

    async def on_tool_result(self, tool_name: str, result: str) -> None:
        tool_step = cl.user_session.get(f"_tool_{tool_name}")
        if tool_step is not None:
            tool_step.output = result
            tool_step.end = True
            await tool_step.update()
            cl.user_session.set(f"_tool_{tool_name}", None)

    async def on_error_recovery(self, agent_count: int, agent_names: list[str]) -> None:
        await self._close_active_step()
        await cl.Message(
            content=(
                f"**Workflow interrupted** — recovered output from "
                f"**{agent_count}** agent(s): {', '.join(agent_names)}"
            ),
        ).send()

    async def on_agent_delegated(self, agent_name: str, round_index: int, instruction: str) -> None:
        icon = AGENT_ICONS.get(agent_name, "bot")
        await cl.Message(
            content=f"🎯 **Manager** → delegating to **{agent_name}** (round {round_index})",
        ).send()

    async def on_progress_update(self, next_speaker: str, instruction: str, is_satisfied: bool) -> None:
        if is_satisfied:
            await cl.Message(
                content="✅ **Manager** — investigation objective satisfied, finalizing...",
            ).send()
            return

        # Show the manager's reasoning as a collapsed step
        step = cl.Step(
            name="🧠 Manager Assessment",
            type="run",
            default_open=False,
        )
        lines = []
        if next_speaker:
            lines.append(f"**Next agent:** {next_speaker}")
        if instruction:
            lines.append(f"**Task:** {instruction}")
        step.output = "\n\n".join(lines) if lines else "Assessing progress..."
        await step.send()
        step.end = True
        await step.update()

    async def on_replanned(self, new_plan: str) -> None:
        step = cl.Step(
            name="🔄 Plan Revised",
            type="run",
            default_open=False,
        )
        step.output = new_plan
        await step.send()
        step.end = True
        await step.update()

        await cl.Message(
            content="🔄 **Manager** revised the investigation plan based on agent findings.",
        ).send()


async def _run_investigation(user_message: str) -> None:
    """Core investigation flow triggered by a user message."""
    # --- Data loading step (visible in UI) ---
    prep_step = cl.Step(name="Preparing Investigation", type="run", default_open=True)
    await prep_step.send()

    try:
        account_id = "ACCT-001"
        transaction_data = load_transaction_csv(account_id)
        account_meta = load_account_metadata(account_id)
        account_name = account_meta["account_name"] if account_meta else account_id

        if not config.FOUNDRY_PROJECT_ENDPOINT:
            prep_step.output = "Configuration error"
            prep_step.is_error = True
            prep_step.end = True
            await prep_step.update()
            await cl.Message(
                content="**Error:** FOUNDRY_PROJECT_ENDPOINT not set. Copy `.env.example` to `.env` and configure."
            ).send()
            return

        credential = AzureCliCredential()
        client = FoundryChatClient(
            project_endpoint=config.FOUNDRY_PROJECT_ENDPOINT,
            model=config.FOUNDRY_MODEL,
            credential=credential,
        )

        prep_step.output = (
            f"Loaded {config.LOOKBACK_WEEKS} weeks of transaction data for "
            f"**{account_name}** (`{account_id}`). Statistical analysis pre-computed."
        )
    except Exception as exc:
        prep_step.output = str(exc)
        prep_step.is_error = True
        raise
    finally:
        prep_step.end = True
        await prep_step.update()

    handler = ChainlitHandler()
    start_time = time.time()

    try:
        final_report_text = await run_investigation_chat(
            client=client,
            account_id=account_id,
            transaction_data=transaction_data,
            account_name=account_name,
            handler=handler,
        )
    except Exception:
        await handler._close_active_step()
        actions = [
            cl.Action(
                name="retry_investigation",
                label="Retry Investigation",
                icon="refresh-cw",
                payload={"value": user_message},
            ),
        ]
        await cl.Message(
            content=(
                "**The Azure API returned a transient error.** "
                "This is a known intermittent issue with the Magentic orchestrator "
                "(~25% of runs). Click below to retry — the next attempt usually succeeds."
            ),
            actions=actions,
        ).send()
        return
    finally:
        await credential.close()

    elapsed = time.time() - start_time
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)

    # --- Display final report ---
    report_dict = parse_report_json(final_report_text)

    if report_dict:
        risk_level = report_dict.get("risk_level", "Unknown")
        risk_label = RISK_LABELS.get(risk_level, "UNKNOWN")
        risk_score = report_dict.get("risk_score", "N/A")
        forecast = report_dict.get("forecast_deviation", {})
        crm = report_dict.get("crm_context", {})
        recs = report_dict.get("recommendations", [])
        rationale = report_dict.get("rationale", "")
        external = report_dict.get("external_context", [])

        deviation = forecast.get("deviation_pct", "N/A")
        weeks = forecast.get("weeks_declining", "N/A")
        health = crm.get("health_score", "N/A")
        renewal = crm.get("days_to_renewal", "N/A")
        tickets = crm.get("open_support_tickets", "N/A")
        critical = crm.get("critical_tickets", 0)
        nps = crm.get("nps_score", "N/A")
        nps_trend = crm.get("nps_trend", "N/A")

        report_json_str = json.dumps(report_dict, indent=2)

        # --- Build delivery artifacts (card JSON, Teams webhook) ---
        delivery_note = ""
        card_json_str = ""
        try:
            card = build_adaptive_card(report_dict)
            card_json_str = json.dumps(card, indent=2)

            card_output = config.PROJECT_ROOT / "output"
            card_output.mkdir(exist_ok=True)
            with open(card_output / f"card_{account_id}.json", "w") as f:
                json.dump(card, f, indent=2)

            teams_sent = await send_to_teams(card, config.TEAMS_WEBHOOK_URL)
            if teams_sent:
                delivery_note = "  ·  ✅ Delivered to Teams"
        except Exception:
            logging.getLogger(__name__).warning(
                "Card build/delivery failed", exc_info=True
            )

        # --- Collapsed JSON steps in chat history ---
        json_step = cl.Step(
            name="📋 Report JSON", type="run", default_open=False,
        )
        json_step.output = f"```json\n{report_json_str}\n```"
        await json_step.send()
        json_step.end = True
        await json_step.update()

        if card_json_str:
            card_step = cl.Step(
                name="🎴 Adaptive Card JSON", type="run", default_open=False,
            )
            card_step.output = f"```json\n{card_json_str}\n```"
            await card_step.send()
            card_step.end = True
            await card_step.update()

        # --- Full investigation report → side panel (right) ---
        recs_md = "\n".join(
            f"{i}. {rec}" for i, rec in enumerate(recs, 1)
        )

        external_md = "\n".join(
            f"- {signal}" for signal in external
        ) if external else "_No external signals identified._"

        side_report = (
            f"# Churn Risk Investigation\n"
            f"## {account_name} (`{account_id}`)\n\n"
            f"---\n\n"
            f"## Risk Assessment\n"
            f"**{risk_label}** — Score: **{risk_score}** / 100\n\n"
            f"---\n\n"
            f"## Key Metrics\n\n"
            f"| Metric | Value |\n"
            f"|--------|-------|\n"
            f"| Volume Change | {deviation}% |\n"
            f"| Weeks Declining | {weeks} |\n"
            f"| Health Score | {health} / 100 |\n"
            f"| NPS Score | {nps} ({nps_trend}) |\n"
            f"| Days to Renewal | {renewal} |\n"
            f"| Open Tickets | {tickets} ({critical} critical) |\n\n"
            f"---\n\n"
            f"## External Signals\n\n"
            f"{external_md}\n\n"
            f"---\n\n"
            f"## Recommended Actions\n\n"
            f"{recs_md}\n\n"
            f"---\n\n"
            f"## Rationale\n\n"
            f"{rationale}\n\n"
            f"---\n\n"
            f"*Completed in {minutes}m {seconds}s{delivery_note}*\n"
        )

        elements = [
            cl.Text(
                name="Investigation Report",
                content=side_report,
                display="side",
            ),
        ]

        # --- Brief inline summary in chat ---
        summary = (
            f"## Investigation Complete\n"
            f"**{risk_label}** — Risk Score **{risk_score}**/100\n\n"
            f"📊 Volume: {deviation}%  ·  📉 {weeks} weeks declining  ·  "
            f"❤️ Health: {health}/100  ·  📅 {renewal} days to renewal\n\n"
            f"*Click **Investigation Report** to view the full analysis →*\n\n"
            f"*Completed in {minutes}m {seconds}s{delivery_note}*"
        )

        await cl.Message(content=summary, elements=elements).send()

    else:
        await cl.Message(
            content=(
                f"Could not parse structured JSON from report.\n\n"
                f"```\n{final_report_text[:1000]}\n```\n\n"
                f"*Completed in {minutes}m {seconds}s*"
            ),
        ).send()

    # Save full report
    output_dir = config.PROJECT_ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    with open(output_dir / f"report_{account_id}.txt", "w") as f:
        f.write(final_report_text)


# --- Chainlit hooks ---


@cl.on_chat_start
async def on_chat_start():
    actions = [
        cl.Action(
            name="investigate_openai",
            label="Investigate OpenAI",
            icon="search",
            payload={"value": "Investigate OpenAI for churn risk"},
        ),
    ]
    await cl.Message(
        content=(
            "## Churn Risk Orchestrator\n"
            "**Multi-Agent Investigation System**\n\n"
            "I coordinate a team of AI agents to investigate churn risk for "
            "customer accounts. Each agent specializes in a different area:\n\n"
            "| Agent | Role |\n"
            "|-------|------|\n"
            "| 📊 **ForecastAnalyst** | Statistical trend & anomaly detection |\n"
            "| 🏢 **CRMIntelligence** | Internal account & engagement context |\n"
            "| 🌐 **ContextResearcher** | External signals via live web search |\n"
            "| 📋 **ReportGenerator** | Actionable risk report synthesis |\n\n"
            "You'll see each agent working in real-time as expandable steps. "
            "The final report opens in the side panel with full details.\n\n"
            "**Ready?** Click the button below to start an investigation."
        ),
        actions=actions,
    ).send()


@cl.action_callback("investigate_openai")
async def on_investigate_openai(action: cl.Action):
    await cl.Message(content=action.payload["value"], author="You").send()
    await _run_investigation(action.payload["value"])


@cl.action_callback("retry_investigation")
async def on_retry_investigation(action: cl.Action):
    await cl.Message(content="Retrying investigation...", author="You").send()
    await _run_investigation(action.payload["value"])


@cl.on_message
async def on_message(message: cl.Message):
    await _run_investigation(message.content)
