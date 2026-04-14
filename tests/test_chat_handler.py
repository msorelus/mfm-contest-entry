"""Tests for the investigation event handler protocol and traced tools."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from unittest.mock import MagicMock

import pytest

from src.workflows.events import InvestigationHandler
from src.tools.traced import traced_tool, make_traced_crm_tools


# --- Protocol compliance ---


class MockHandler:
    """Minimal InvestigationHandler implementation for testing."""

    def __init__(self):
        self.events: list[tuple[str, ...]] = []

    async def on_investigation_start(self, account_name, account_id):
        self.events.append(("investigation_start", account_name, account_id))

    async def on_plan_review(self, plan_text, event_data):
        self.events.append(("plan_review", plan_text))
        return event_data.approve()

    async def on_agent_start(self, agent_name):
        self.events.append(("agent_start", agent_name))

    async def on_agent_stream(self, agent_name, chunk):
        self.events.append(("agent_stream", agent_name, chunk))

    async def on_agent_done(self, agent_name, elapsed, output):
        self.events.append(("agent_done", agent_name))

    async def on_tool_call(self, tool_name, args):
        self.events.append(("tool_call", tool_name))

    async def on_tool_result(self, tool_name, result):
        self.events.append(("tool_result", tool_name))

    async def on_error_recovery(self, agent_count, agent_names):
        self.events.append(("error_recovery", agent_count))

    async def on_agent_delegated(self, agent_name, round_index, instruction):
        self.events.append(("agent_delegated", agent_name, round_index))

    async def on_progress_update(self, next_speaker, instruction, is_satisfied):
        self.events.append(("progress_update", next_speaker, instruction, is_satisfied))

    async def on_replanned(self, new_plan):
        self.events.append(("replanned", new_plan))


def test_mock_handler_satisfies_protocol():
    """MockHandler should satisfy the InvestigationHandler protocol."""
    handler = MockHandler()
    assert isinstance(handler, InvestigationHandler)


# --- New trace event handler tests ---


@pytest.mark.asyncio
async def test_handler_on_agent_delegated():
    """on_agent_delegated records agent name and round index."""
    handler = MockHandler()
    await handler.on_agent_delegated("ForecastAnalyst", 1, "Analyze trends")
    assert len(handler.events) == 1
    assert handler.events[0] == ("agent_delegated", "ForecastAnalyst", 1)


@pytest.mark.asyncio
async def test_handler_on_progress_update_not_satisfied():
    """on_progress_update records next speaker and instruction when not satisfied."""
    handler = MockHandler()
    await handler.on_progress_update("CRMIntelligence", "Pull account data", False)
    assert len(handler.events) == 1
    assert handler.events[0] == ("progress_update", "CRMIntelligence", "Pull account data", False)


@pytest.mark.asyncio
async def test_handler_on_progress_update_satisfied():
    """on_progress_update records is_satisfied=True when objective is met."""
    handler = MockHandler()
    await handler.on_progress_update("", "", True)
    assert handler.events[0][3] is True


@pytest.mark.asyncio
async def test_handler_on_replanned():
    """on_replanned records the new plan text."""
    handler = MockHandler()
    await handler.on_replanned("Revised: add deeper CRM analysis")
    assert handler.events[0] == ("replanned", "Revised: add deeper CRM analysis")


@pytest.mark.asyncio
async def test_handler_full_trace_sequence():
    """Simulate a realistic investigation event sequence and verify ordering."""
    handler = MockHandler()

    await handler.on_investigation_start("OpenAI", "ACCT-001")
    await handler.on_agent_delegated("ForecastAnalyst", 1, "")
    await handler.on_agent_start("ForecastAnalyst")
    await handler.on_agent_stream("ForecastAnalyst", "Analyzing...")
    await handler.on_agent_done("ForecastAnalyst", 5.2, "Analysis complete")
    await handler.on_progress_update("CRMIntelligence", "Pull account profile", False)
    await handler.on_agent_delegated("CRMIntelligence", 2, "")
    await handler.on_agent_start("CRMIntelligence")
    await handler.on_tool_call("get_account_profile", {"account_id": "ACCT-001"})
    await handler.on_tool_result("get_account_profile", "{...}")
    await handler.on_agent_done("CRMIntelligence", 12.0, "CRM data retrieved")
    await handler.on_progress_update("", "", True)

    assert len(handler.events) == 12

    # Verify key ordering
    event_types = [e[0] for e in handler.events]
    assert event_types[0] == "investigation_start"
    assert event_types[1] == "agent_delegated"
    assert event_types[2] == "agent_start"
    assert event_types[5] == "progress_update"
    assert event_types[-1] == "progress_update"

    # First delegation is ForecastAnalyst round 1
    assert handler.events[1] == ("agent_delegated", "ForecastAnalyst", 1)
    # Second delegation is CRMIntelligence round 2
    assert handler.events[6] == ("agent_delegated", "CRMIntelligence", 2)
    # Last progress update has is_satisfied=True
    assert handler.events[-1][3] is True


# --- Orchestrator event dispatch (simulated SDK events) ---


@dataclass
class _FakeLedgerItem:
    reason: str
    answer: str | bool


@dataclass
class _FakeLedger:
    is_request_satisfied: _FakeLedgerItem
    is_in_loop: _FakeLedgerItem
    is_progress_being_made: _FakeLedgerItem
    next_speaker: _FakeLedgerItem
    instruction_or_question: _FakeLedgerItem


@pytest.mark.asyncio
async def test_progress_ledger_dispatch():
    """Verify progress ledger fields are correctly extracted and dispatched."""
    from agent_framework.orchestrations import MagenticProgressLedger

    handler = MockHandler()

    ledger = MagenticProgressLedger.from_dict({
        "is_request_satisfied": {"reason": "Still working", "answer": False},
        "is_in_loop": {"reason": "", "answer": False},
        "is_progress_being_made": {"reason": "Yes", "answer": True},
        "next_speaker": {"reason": "Needs CRM data", "answer": "CRMIntelligence"},
        "instruction_or_question": {"reason": "", "answer": "Pull the full account profile for ACCT-001"},
    })

    # Simulate what churn_investigation.py does
    next_spk = ledger.next_speaker.answer if ledger.next_speaker else ""
    instr = ledger.instruction_or_question.answer if ledger.instruction_or_question else ""
    satisfied = ledger.is_request_satisfied.answer if ledger.is_request_satisfied else False

    await handler.on_progress_update(str(next_spk), str(instr), bool(satisfied))

    assert len(handler.events) == 1
    event = handler.events[0]
    assert event[0] == "progress_update"
    assert event[1] == "CRMIntelligence"
    assert event[2] == "Pull the full account profile for ACCT-001"
    assert event[3] is False


@pytest.mark.asyncio
async def test_progress_ledger_satisfied_dispatch():
    """When is_request_satisfied is True, handler receives satisfied=True."""
    from agent_framework.orchestrations import MagenticProgressLedger

    handler = MockHandler()

    ledger = MagenticProgressLedger.from_dict({
        "is_request_satisfied": {"reason": "All agents reported", "answer": True},
        "is_in_loop": {"reason": "", "answer": False},
        "is_progress_being_made": {"reason": "", "answer": True},
        "next_speaker": {"reason": "", "answer": "ReportGenerator"},
        "instruction_or_question": {"reason": "", "answer": "Synthesize final report"},
    })

    satisfied = ledger.is_request_satisfied.answer
    await handler.on_progress_update(
        str(ledger.next_speaker.answer),
        str(ledger.instruction_or_question.answer),
        bool(satisfied),
    )

    assert handler.events[0][3] is True


@pytest.mark.asyncio
async def test_group_chat_delegation_dispatch():
    """GroupChatRequestSentEvent fields are correctly forwarded to handler."""
    from agent_framework.orchestrations import GroupChatRequestSentEvent

    handler = MockHandler()

    event = GroupChatRequestSentEvent(
        round_index=3,
        participant_name="ContextResearcher",
    )

    await handler.on_agent_delegated(event.participant_name, event.round_index, "")

    assert len(handler.events) == 1
    assert handler.events[0] == ("agent_delegated", "ContextResearcher", 3)


# --- Traced tool wrappers ---


def test_traced_tool_wraps_function():
    """traced_tool should preserve the original function's name and call it."""
    handler = MockHandler()

    def my_tool(account_id: str) -> str:
        return f"result for {account_id}"

    wrapped = traced_tool(my_tool, handler)

    assert wrapped.__name__ == "my_tool"
    result = wrapped(account_id="ACCT-001")
    assert result == "result for ACCT-001"


def test_make_traced_crm_tools_returns_three():
    """make_traced_crm_tools should return exactly 3 traced tool functions."""
    handler = MockHandler()
    tools = make_traced_crm_tools(handler)
    assert len(tools) == 3
    names = [t.__name__ for t in tools]
    assert "get_account_profile" in names
    assert "get_engagement_history" in names
    assert "get_support_tickets" in names


def test_traced_crm_tool_calls_original():
    """Traced CRM tools should return the same data as the originals."""
    handler = MockHandler()
    tools = make_traced_crm_tools(handler)
    profile_tool = [t for t in tools if t.__name__ == "get_account_profile"][0]

    result = profile_tool(account_id="ACCT-001")
    # CRM mock returns a dict for valid accounts
    assert isinstance(result, dict)
    assert result["account_id"] == "ACCT-001"


def test_traced_crm_tool_invalid_account():
    """Traced CRM tools should preserve error behavior from originals."""
    handler = MockHandler()
    tools = make_traced_crm_tools(handler)
    profile_tool = [t for t in tools if t.__name__ == "get_account_profile"][0]

    result = profile_tool(account_id="INVALID")
    # CRM mock returns a dict with an error key for invalid accounts
    assert isinstance(result, dict)
    assert "error" in result
