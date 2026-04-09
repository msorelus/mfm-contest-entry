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
from src.workflows.churn_investigation import build_task_prompt, run_investigation_chat
from src.delivery.teams_card import build_adaptive_card, parse_report_json, send_to_teams

# Suppress noisy SDK logs (same as main.py)
logging.getLogger("agent_framework_orchestrations").setLevel(logging.ERROR)
logging.getLogger("agent_framework").setLevel(logging.ERROR)
logging.getLogger("azure").setLevel(logging.ERROR)

# Lucide icon names mapped to each agent
AGENT_ICONS = {
    "ForecastAnalyst": "trending-down",
    "CRMIntelligence": "building-2",
    "ContextResearcher": "globe",
    "ReportGenerator": "file-text",
    "Manager": "target",
}

# Lucide icon names for risk levels
RISK_LABELS = {
    "Critical": "CRITICAL",
    "High": "HIGH",
    "Medium": "MEDIUM",
    "Low": "LOW",
}

# Stream delay per token (seconds) — tuned for natural reading pace
_STREAM_DELAY = 0.018


async def _stream_message(text: str, **kwargs) -> cl.Message:
    """Send a message that streams in word-by-word at a steady pace."""
    msg = cl.Message(content="", **kwargs)
    await msg.send()
    for token in text.split(" "):
        await msg.stream_token(token + " ")
        await asyncio.sleep(_STREAM_DELAY)
    await msg.update()
    return msg


class ChainlitHandler:
    """Maps orchestration events to Chainlit Steps and Messages (inline in chat)."""

    def __init__(self):
        self._active_step: cl.Step | None = None
        self._step_start: float = 0.0

    async def on_investigation_start(self, account_name: str, account_id: str) -> None:
        await _stream_message(
            f"**Starting investigation for {account_name}** (`{account_id}`)\n\n"
            f"Loading {config.LOOKBACK_WEEKS} weeks of transaction data and "
            f"pre-computing statistical analysis..."
        )

    async def on_plan_review(
        self, plan_text: str, event_data: MagenticPlanReviewRequest
    ) -> MagenticPlanReviewResponse:
        """Show the plan with Approve/Revise action buttons."""
        res = await cl.AskActionMessage(
            content=f"**Investigation Plan**\n\n{plan_text}",
            actions=[
                cl.Action(
                    name="approve_plan",
                    label="Approve Plan",
                    icon="check",
                    payload={"value": "approve"},
                ),
                cl.Action(
                    name="revise_plan",
                    label="Revise Plan",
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
                await cl.Message(content=f"Revision sent: _{feedback.content}_").send()
                return event_data.revise(feedback.content)

        await _stream_message("Plan approved — agents starting...")
        return event_data.approve()

    async def on_agent_start(self, agent_name: str) -> None:
        if self._active_step:
            self._active_step.end = True
            await self._active_step.update()

        icon = AGENT_ICONS.get(agent_name, "bot")
        step = cl.Step(name=agent_name, type="run", icon=icon)
        step.input = f"Agent {agent_name} is working..."
        self._active_step = step
        self._step_start = time.time()
        await step.send()

    async def on_agent_stream(self, agent_name: str, chunk: str) -> None:
        if self._active_step:
            await self._active_step.stream_token(chunk)

    async def on_agent_done(self, agent_name: str, elapsed: float, output: str) -> None:
        if self._active_step:
            self._active_step.name = f"{agent_name} ({elapsed:.0f}s)"
            display_output = output[:500] + "..." if len(output) > 500 else output
            self._active_step.output = display_output
            self._active_step.end = True
            await self._active_step.update()
            self._active_step = None

    async def on_tool_call(self, tool_name: str, args: dict) -> None:
        """Show tool calls as nested steps inside the current agent step."""
        if self._active_step:
            tool_step = cl.Step(
                name=tool_name,
                type="tool",
                icon="wrench",
                parent_id=self._active_step.id,
            )
            arg_str = ", ".join(f"{k}={v}" for k, v in args.items()) if args else ""
            tool_step.input = arg_str
            await tool_step.send()
            cl.user_session.set(f"tool_step_{tool_name}", tool_step)

    async def on_tool_result(self, tool_name: str, result: str) -> None:
        tool_step = cl.user_session.get(f"tool_step_{tool_name}")
        if tool_step:
            tool_step.output = result
            tool_step.end = True
            await tool_step.update()

    async def on_error_recovery(self, agent_count: int, agent_names: list[str]) -> None:
        if self._active_step:
            self._active_step.end = True
            await self._active_step.update()
            self._active_step = None

        await _stream_message(
            f"**Workflow interrupted** — recovered output from "
            f"**{agent_count}** agent(s): {', '.join(agent_names)}"
        )


async def _run_investigation(user_message: str) -> None:
    """Core investigation flow triggered by a user message."""
    account_id = "ACCT-001"
    transaction_data = load_transaction_csv(account_id)
    account_meta = load_account_metadata(account_id)
    account_name = account_meta["account_name"] if account_meta else account_id

    if not config.FOUNDRY_PROJECT_ENDPOINT:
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
        risk_css = f"risk-{risk_level.lower()}"
        risk_score = report_dict.get("risk_score", "N/A")
        forecast = report_dict.get("forecast_deviation", {})
        crm = report_dict.get("crm_context", {})
        recs = report_dict.get("recommendations", [])

        report_json_str = json.dumps(report_dict, indent=2)
        elements = [
            cl.Text(
                name=f"report_{account_id}.json",
                content=report_json_str,
                display="side",
                language="json",
            ),
        ]

        delivery_html = ""
        try:
            card = build_adaptive_card(report_dict)
            card_json_str = json.dumps(card, indent=2)
            elements.append(
                cl.Text(
                    name=f"adaptive_card_{account_id}.json",
                    content=card_json_str,
                    display="side",
                    language="json",
                ),
            )

            card_output = config.PROJECT_ROOT / "output"
            card_output.mkdir(exist_ok=True)
            card_file = card_output / f"card_{account_id}.json"
            with open(card_file, "w") as f:
                json.dump(card, f, indent=2)

            teams_sent = await send_to_teams(card, config.TEAMS_WEBHOOK_URL)
            if teams_sent:
                delivery_html = '<div style="margin-top:8px;color:#86EFAC;font-size:0.85rem;">Adaptive Card delivered to Teams</div>'
        except Exception:
            pass

        # Build polished HTML report card
        recs_html = ""
        for i, rec in enumerate(recs, 1):
            recs_html += f'<div class="recommendation"><strong>{i}.</strong> {rec}</div>'

        rationale = report_dict.get("rationale", "")
        rationale_html = ""
        if rationale:
            rationale_html = f"""
            <div class="section-title">Rationale</div>
            <div class="rationale">{rationale}</div>"""

        deviation = forecast.get("deviation_pct", "N/A")
        weeks = forecast.get("weeks_declining", "N/A")
        health = crm.get("health_score", "N/A")
        renewal = crm.get("days_to_renewal", "N/A")
        tickets = crm.get("open_support_tickets", "N/A")
        critical = crm.get("critical_tickets", 0)

        html = f"""<div class="report-card">
  <h2>Investigation Complete</h2>
  <span class="risk-badge {risk_css}">{risk_label}</span>
  <span style="color:#8B8FA3;margin-left:8px;font-size:0.9rem;">{risk_score} / 100</span>

  <div class="kpi-grid">
    <div class="kpi-item">
      <div class="kpi-label">Volume Change</div>
      <div class="kpi-value">{deviation}%</div>
    </div>
    <div class="kpi-item">
      <div class="kpi-label">Weeks Declining</div>
      <div class="kpi-value">{weeks}</div>
    </div>
    <div class="kpi-item">
      <div class="kpi-label">Health Score</div>
      <div class="kpi-value">{health}/100</div>
    </div>
    <div class="kpi-item">
      <div class="kpi-label">Days to Renewal</div>
      <div class="kpi-value">{renewal}</div>
    </div>
    <div class="kpi-item">
      <div class="kpi-label">Open Tickets</div>
      <div class="kpi-value">{tickets}</div>
    </div>
    <div class="kpi-item">
      <div class="kpi-label">Critical Tickets</div>
      <div class="kpi-value">{critical}</div>
    </div>
  </div>

  <div class="section-title">Recommended Actions</div>
  {recs_html}
  {rationale_html}

  <div class="footer">
    Completed in {minutes}m {seconds}s{delivery_html}
  </div>
</div>"""

        await cl.Message(content=html, elements=elements).send()

    else:
        await _stream_message(
            f"Could not parse structured JSON from report.\n\n"
            f"```\n{final_report_text[:1000]}\n```\n\n"
            f"*Completed in {minutes}m {seconds}s*"
        )

    # Save full report text
    output_dir = config.PROJECT_ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    report_file = output_dir / f"report_{account_id}.txt"
    with open(report_file, "w") as f:
        f.write(final_report_text)


# --- Chainlit lifecycle hooks ---


@cl.on_chat_start
async def on_chat_start():
    """Send welcome message with a preset investigation prompt."""
    actions = [
        cl.Action(
            name="investigate_contoso",
            label="Investigate Contoso Ltd",
            icon="search",
            payload={"value": "Investigate Contoso Ltd for churn risk"},
        ),
    ]
    await cl.Message(
        content=(
            "## MFM Churn Risk Orchestrator\n"
            "**Multi-Agent Investigation System**\n\n"
            "I coordinate a team of AI agents to investigate churn risk for "
            "customer accounts. Each agent specializes in a different area:\n\n"
            "- **ForecastAnalyst** — statistical trend analysis\n"
            "- **CRMIntelligence** — internal account context\n"
            "- **ContextResearcher** — external business signals\n"
            "- **ReportGenerator** — actionable risk report\n\n"
            "You'll see each agent working in real-time as expandable steps "
            "in the conversation.\n\n"
            "**Try it:** Click the button below or type a message to start."
        ),
        actions=actions,
    ).send()


@cl.action_callback("investigate_contoso")
async def on_investigate_contoso(action: cl.Action):
    """Handle the preset investigation button."""
    await action.remove()
    await cl.Message(content=action.payload["value"], author="You").send()
    await _run_investigation(action.payload["value"])


@cl.on_message
async def on_message(message: cl.Message):
    """Handle user messages — trigger an investigation."""
    await _run_investigation(message.content)
