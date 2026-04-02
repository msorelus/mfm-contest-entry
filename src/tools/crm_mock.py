"""Mock CRM function tools for the CRM Intelligence Agent.

In production, these would wrap Dynamics 365 / Dataverse REST API calls.
For the contest demo, they return realistic synthetic data for Contoso Ltd.
"""

from typing import Annotated


def get_account_profile(
    account_id: Annotated[str, "The account ID to retrieve profile for"],
) -> dict:
    """Retrieve account profile including contract dates, health score, and metadata."""
    accounts = {
        "ACCT-001": {
            "account_id": "ACCT-001",
            "account_name": "Contoso Ltd",
            "industry": "Financial Services",
            "contract_start": "2024-07-01",
            "contract_renewal": "2026-06-30",
            "annual_contract_value": 485000,
            "health_score": 45,
            "csm_name": "Jordan Rivera",
            "csm_notes": (
                "Customer expressed concerns about pricing in Feb QBR. "
                "Asked about competitor capabilities. Sentiment was cautious."
            ),
            "account_tier": "Enterprise",
            "days_to_renewal": 89,
        },
    }
    return accounts.get(account_id, {"error": f"Account {account_id} not found"})


def get_engagement_history(
    account_id: Annotated[str, "The account ID to retrieve engagement history for"],
) -> dict:
    """Retrieve recent engagement history: meetings, emails, and interactions."""
    history = {
        "ACCT-001": {
            "account_id": "ACCT-001",
            "last_executive_meeting": "2026-01-15",
            "last_csm_check_in": "2026-02-10",
            "meetings_last_90_days": 2,
            "meetings_prior_90_days": 5,
            "email_response_rate": "62%",
            "last_nps_score": 6,
            "nps_trend": "declining (was 8 six months ago)",
            "recent_interactions": [
                {
                    "date": "2026-02-10",
                    "type": "QBR",
                    "notes": "Pricing concerns raised. Customer asked about competitor features.",
                },
                {
                    "date": "2026-01-15",
                    "type": "Exec meeting",
                    "notes": "Discussed product roadmap. Customer seemed engaged but noncommittal.",
                },
                {
                    "date": "2025-12-20",
                    "type": "Support escalation",
                    "notes": "Major outage incident. Customer VP called directly.",
                },
            ],
        },
    }
    return history.get(account_id, {"error": f"No engagement history for {account_id}"})


def get_support_tickets(
    account_id: Annotated[str, "The account ID to retrieve support tickets for"],
) -> dict:
    """Retrieve open and recent support tickets with severity and status."""
    tickets = {
        "ACCT-001": {
            "account_id": "ACCT-001",
            "open_tickets": 3,
            "critical_open": 1,
            "avg_resolution_time_days": 8.5,
            "sla_breaches_last_90_days": 2,
            "tickets": [
                {
                    "id": "TKT-4521",
                    "severity": "Critical",
                    "status": "Open",
                    "age_days": 12,
                    "subject": "API latency exceeding SLA thresholds",
                    "description": "P95 latency >500ms since March migration. "
                    "Affecting customer's real-time trading dashboard.",
                },
                {
                    "id": "TKT-4498",
                    "severity": "High",
                    "status": "Open",
                    "age_days": 18,
                    "subject": "Report export failing for large datasets",
                    "description": "CSV exports timeout for datasets >100k rows. "
                    "Customer needs this for quarterly compliance reporting.",
                },
                {
                    "id": "TKT-4455",
                    "severity": "Medium",
                    "status": "Open",
                    "age_days": 25,
                    "subject": "Dashboard timezone display incorrect",
                    "description": "All timestamps showing UTC instead of EST. "
                    "Confusing for customer's East Coast trading team.",
                },
            ],
        },
    }
    return tickets.get(account_id, {"error": f"No support tickets for {account_id}"})
