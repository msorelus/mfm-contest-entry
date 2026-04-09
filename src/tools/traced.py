"""Traced tool wrappers that emit handler callbacks when invoked.

These wrap the CRM mock tools so the Chainlit UI can show tool calls
as nested steps inside agent steps.
"""

from __future__ import annotations

from functools import wraps
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from src.workflows.events import InvestigationHandler


def traced_tool(fn: Callable, handler: InvestigationHandler) -> Callable:
    """Wrap a sync tool function to emit on_tool_call/on_tool_result events.

    The wrapper is sync (matching the original tool signature) but fires
    async handler callbacks via a helper that works in running event loops.
    When no event loop is running (e.g. in tests), callbacks are silently skipped.
    """
    import asyncio

    @wraps(fn)
    def wrapper(*args, **kwargs):
        tool_name = fn.__name__
        # Fire-and-forget the async callbacks from sync context
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(handler.on_tool_call(tool_name, kwargs))
        except RuntimeError:
            pass  # No running loop (e.g. tests) — skip tracing

        result = fn(*args, **kwargs)

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(handler.on_tool_result(tool_name, str(result)[:200]))
        except RuntimeError:
            pass

        return result

    return wrapper


def make_traced_crm_tools(handler: InvestigationHandler) -> list[Callable]:
    """Create traced versions of all CRM mock tools."""
    from src.tools.crm_mock import (
        get_account_profile,
        get_engagement_history,
        get_support_tickets,
    )

    return [
        traced_tool(get_account_profile, handler),
        traced_tool(get_engagement_history, handler),
        traced_tool(get_support_tickets, handler),
    ]
