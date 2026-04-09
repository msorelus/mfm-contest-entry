"""Tests for the investigation event handler protocol and traced tools."""

from __future__ import annotations

import asyncio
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


def test_mock_handler_satisfies_protocol():
    """MockHandler should satisfy the InvestigationHandler protocol."""
    handler = MockHandler()
    assert isinstance(handler, InvestigationHandler)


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
