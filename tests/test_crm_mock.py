"""Tests for CRM mock function tools."""

from src.tools.crm_mock import (
    get_account_profile,
    get_engagement_history,
    get_support_tickets,
)


def test_get_account_profile_valid():
    result = get_account_profile("ACCT-001")
    assert result["account_id"] == "ACCT-001"
    assert result["account_name"] == "Contoso Ltd"
    assert result["health_score"] == 45
    assert result["days_to_renewal"] == 89
    assert "contract_renewal" in result


def test_get_account_profile_invalid():
    result = get_account_profile("ACCT-999")
    assert "error" in result


def test_get_engagement_history_valid():
    result = get_engagement_history("ACCT-001")
    assert result["account_id"] == "ACCT-001"
    assert result["meetings_last_90_days"] == 2
    assert result["last_nps_score"] == 6
    assert len(result["recent_interactions"]) == 3


def test_get_engagement_history_invalid():
    result = get_engagement_history("ACCT-999")
    assert "error" in result


def test_get_support_tickets_valid():
    result = get_support_tickets("ACCT-001")
    assert result["open_tickets"] == 3
    assert result["critical_open"] == 1
    assert len(result["tickets"]) == 3
    assert result["tickets"][0]["severity"] == "Critical"


def test_get_support_tickets_invalid():
    result = get_support_tickets("ACCT-999")
    assert "error" in result
