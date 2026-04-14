"""Investigation event handler protocol for UI-agnostic orchestration callbacks."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from agent_framework.orchestrations import MagenticPlanReviewRequest, MagenticPlanReviewResponse


@runtime_checkable
class InvestigationHandler(Protocol):
    """Protocol for receiving orchestration events from run_investigation_chat().

    Implementations map these callbacks to a UI layer (Chainlit, Rich CLI, etc.).
    """

    async def on_investigation_start(self, account_name: str, account_id: str) -> None:
        """Called when the investigation begins."""
        ...

    async def on_plan_review(
        self, plan_text: str, event_data: MagenticPlanReviewRequest
    ) -> MagenticPlanReviewResponse:
        """Called when the orchestrator requests human plan review.

        Must return an approved or revised response.
        """
        ...

    async def on_agent_start(self, agent_name: str) -> Any:
        """Called when an agent begins working. Returns context (e.g. a Step handle)."""
        ...

    async def on_agent_stream(self, agent_name: str, chunk: str) -> None:
        """Called for each streamed text chunk from an agent."""
        ...

    async def on_agent_done(self, agent_name: str, elapsed: float, output: str) -> None:
        """Called when an agent finishes with its total elapsed time and output."""
        ...

    async def on_tool_call(self, tool_name: str, args: dict) -> None:
        """Called when a traced tool is invoked."""
        ...

    async def on_tool_result(self, tool_name: str, result: str) -> None:
        """Called when a traced tool returns."""
        ...

    async def on_agent_delegated(self, agent_name: str, round_index: int, instruction: str) -> None:
        """Called when the manager delegates a task to an agent."""
        ...

    async def on_progress_update(self, next_speaker: str, instruction: str, is_satisfied: bool) -> None:
        """Called when the manager updates the progress ledger."""
        ...

    async def on_replanned(self, new_plan: str) -> None:
        """Called when the manager revises the plan mid-investigation."""
        ...

    async def on_error_recovery(self, agent_count: int, agent_names: list[str]) -> None:
        """Called when the workflow hits an error and recovers partial output."""
        ...
