"""Tests for Teams Adaptive Card builder."""

import json

import pytest
from pydantic import ValidationError

from src.delivery.models import ChurnRiskReport
from src.delivery.teams_card import build_adaptive_card, parse_report_json


SAMPLE_REPORT = {
    "account_id": "ACCT-001",
    "account_name": "Contoso Ltd",
    "risk_level": "High",
    "risk_score": 82,
    "forecast_deviation": {
        "actual_volume": 1240,
        "predicted_volume": 1650,
        "deviation_pct": -24.8,
        "weeks_declining": 4,
        "confidence": 0.92,
        "model_used": "holt_winters",
    },
    "crm_context": {
        "contract_renewal": "2026-06-30",
        "days_to_renewal": 89,
        "last_csm_meeting": "2026-02-10",
        "open_support_tickets": 3,
        "critical_tickets": 1,
        "health_score": 45,
        "nps_score": 6,
        "nps_trend": "declining",
    },
    "external_context": [
        "Contoso announced Q4 cost-cutting (Reuters, Mar 2026)",
    ],
    "recommendations": [
        "Schedule executive business review within 2 weeks",
        "Resolve all 3 open support tickets before renewal",
        "Prepare renewal risk mitigation plan",
    ],
    "rationale": "Transaction volume declined 24.8% with high confidence.",
}


def test_build_adaptive_card_structure():
    card = build_adaptive_card(SAMPLE_REPORT)
    assert card["type"] == "AdaptiveCard"
    assert card["version"] == "1.5"
    assert len(card["body"]) > 0
    # Actions are inline ActionSets in body (not top-level)
    action_sets = [e for e in card["body"] if e.get("type") == "ActionSet"]
    assert len(action_sets) >= 1
    # Verify risk banner container exists with correct style
    risk_banner = next(
        (e for e in card["body"]
         if e.get("type") == "Container" and e.get("style") == "warning"),
        None,
    )
    assert risk_banner is not None  # "High" → warning


def test_build_adaptive_card_substitution():
    card = build_adaptive_card(SAMPLE_REPORT)
    card_str = json.dumps(card)
    assert "Contoso Ltd" in card_str
    assert "High" in card_str
    assert "82" in card_str
    # No unsubstituted placeholders
    assert "${" not in card_str


def test_parse_report_json_plain():
    report = parse_report_json(json.dumps(SAMPLE_REPORT))
    assert report is not None
    assert report["account_id"] == "ACCT-001"


def test_parse_report_json_fenced():
    text = f"Here is the report:\n```json\n{json.dumps(SAMPLE_REPORT)}\n```"
    report = parse_report_json(text)
    assert report is not None
    assert report["risk_level"] == "High"


def test_parse_report_json_invalid():
    report = parse_report_json("This is not JSON at all.")
    assert report is None


# --- Pydantic validation tests ---


def test_valid_report_passes_validation():
    validated = ChurnRiskReport.model_validate(SAMPLE_REPORT)
    assert validated.account_id == "ACCT-001"
    assert validated.risk_level == "High"
    assert validated.forecast_deviation.weeks_declining == 4


def test_missing_account_id_raises():
    bad = {**SAMPLE_REPORT}
    del bad["account_id"]
    with pytest.raises(ValidationError):
        ChurnRiskReport.model_validate(bad)


def test_invalid_risk_level_normalised():
    report = {**SAMPLE_REPORT, "risk_level": "high"}
    validated = ChurnRiskReport.model_validate(report)
    assert validated.risk_level == "High"


def test_unknown_risk_level_defaults_to_medium():
    report = {**SAMPLE_REPORT, "risk_level": "severe"}
    validated = ChurnRiskReport.model_validate(report)
    assert validated.risk_level == "Medium"


def test_defaults_fill_missing_optional_fields():
    minimal = {"account_id": "ACCT-999"}
    validated = ChurnRiskReport.model_validate(minimal)
    assert validated.account_name == "Unknown"
    assert validated.risk_score == 0
    assert validated.forecast_deviation.weeks_declining == 0
    assert validated.crm_context.contract_renewal == "N/A"


def test_build_adaptive_card_rejects_bad_report():
    with pytest.raises(ValidationError):
        build_adaptive_card({"not_a": "valid report"})
