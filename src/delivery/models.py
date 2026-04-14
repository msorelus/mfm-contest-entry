"""Pydantic models for validating churn risk report data before card generation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class ForecastDeviation(BaseModel):
    """Statistical forecast deviation data from the analysis tool."""

    actual_volume: int | float | None = 0
    predicted_volume: int | float | None = 0
    deviation_pct: int | float = 0
    weeks_declining: int = 0
    confidence: float = Field(default=0, ge=0, le=100)
    model_used: str | None = None

    @field_validator("actual_volume", "predicted_volume", mode="before")
    @classmethod
    def _coerce_volume(cls, v: object) -> int | float | None:
        """Accept None from LLM outputs gracefully."""
        if v is None:
            return None
        if isinstance(v, (int, float)):
            return v
        return 0

    @field_validator("confidence", mode="before")
    @classmethod
    def _normalise_confidence(cls, v: object) -> float:
        """Accept both 0-1 and 0-100 ranges, store as-is for the card builder."""
        if isinstance(v, (int, float)):
            return float(v)
        return 0.0


class CRMContext(BaseModel):
    """CRM account context surfaced by the CRMIntelligence agent."""

    contract_renewal: str | None = "N/A"
    days_to_renewal: int | float = 0
    last_csm_meeting: str | None = None
    open_support_tickets: int = 0
    critical_tickets: int = 0
    health_score: int | float = 0
    nps_score: int | float = 0
    nps_trend: str = "—"


class ChurnRiskReport(BaseModel):
    """Top-level report produced by the ReportGenerator agent.

    Validated before the Adaptive Card template substitution to ensure
    all required fields are present and correctly typed.
    """

    account_id: str
    account_name: str = "Unknown"
    risk_level: Literal["Critical", "High", "Medium", "Low"] = "Medium"
    risk_score: int | float = Field(default=0, ge=0, le=100)
    forecast_deviation: ForecastDeviation = Field(default_factory=ForecastDeviation)
    crm_context: CRMContext = Field(default_factory=CRMContext)
    external_context: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list, max_length=10)
    rationale: str = ""

    @field_validator("risk_level", mode="before")
    @classmethod
    def _normalise_risk_level(cls, v: object) -> str:
        """Handle case-insensitive / free-text risk levels from the LLM."""
        if not isinstance(v, str):
            return "Medium"
        normalised = v.strip().capitalize()
        if normalised in {"Critical", "High", "Medium", "Low"}:
            return normalised
        return "Medium"
