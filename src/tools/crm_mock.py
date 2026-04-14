"""Mock CRM function tools for the CRM Intelligence Agent.

In production, these would wrap Dynamics 365 / Dataverse REST API calls.
For the contest demo, they return realistic synthetic data grounded in
publicly available OpenAI business information (revenue, headcount,
restructuring timeline, etc.).
"""

from typing import Annotated


def get_account_profile(
    account_id: Annotated[str, "The account ID to retrieve profile for"],
) -> dict:
    """Retrieve account profile including contract dates, health score, and metadata."""
    accounts = {
        "ACCT-001": {
            "account_id": "ACCT-001",
            "account_name": "OpenAI",
            "industry": "AI / Technology",
            "contract_start": "2025-01-15",
            "contract_renewal": "2026-07-14",
            "annual_contract_value": 2400000,
            "health_score": 38,
            "csm_name": "Jordan Rivera",
            "csm_notes": (
                "Account underwent major restructuring (nonprofit → for-profit) in "
                "late 2025. New procurement team reviewing all vendor contracts. "
                "VP Engineering raised concerns about building equivalent "
                "capabilities in-house. Competitive eval underway."
            ),
            "account_tier": "Strategic",
            "days_to_renewal": 92,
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
            "last_executive_meeting": "2026-01-22",
            "last_csm_check_in": "2026-02-18",
            "meetings_last_90_days": 2,
            "meetings_prior_90_days": 7,
            "email_response_rate": "41%",
            "last_nps_score": 5,
            "nps_trend": "declining (was 8 six months ago, dropped to 5)",
            "recent_interactions": [
                {
                    "date": "2026-02-18",
                    "type": "QBR",
                    "notes": (
                        "VP Engineering said they're evaluating building an internal "
                        "platform. Questioned ROI of our analytics layer vs. doing "
                        "it on top of their own infrastructure. Procurement flagged "
                        "$2.4M ACV as part of a broader vendor consolidation review."
                    ),
                },
                {
                    "date": "2026-01-22",
                    "type": "Exec meeting",
                    "notes": (
                        "Met with their new CFO (appointed after for-profit restructuring). "
                        "Strong cost-discipline mandate across all vendor spend. "
                        "They're burning ~$5B/year on compute and scrutinizing every "
                        "non-core contract."
                    ),
                },
                {
                    "date": "2025-12-10",
                    "type": "Support escalation",
                    "notes": (
                        "Platform outage impacted their inference pipeline monitoring. "
                        "Their on-call team escalated to our VP of Engineering. "
                        "Resolution took 14 hours — they cited this as a trust issue."
                    ),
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
            "open_tickets": 4,
            "critical_open": 1,
            "avg_resolution_time_days": 9.2,
            "sla_breaches_last_90_days": 3,
            "tickets": [
                {
                    "id": "TKT-7201",
                    "severity": "Critical",
                    "status": "Open",
                    "age_days": 8,
                    "subject": "Data pipeline latency exceeding SLA during peak inference loads",
                    "description": (
                        "P95 latency >800ms during peak hours (10am-2pm PT). "
                        "Directly impacts their model serving monitoring dashboard. "
                        "Their platform team is considering migrating this workload in-house."
                    ),
                },
                {
                    "id": "TKT-7185",
                    "severity": "High",
                    "status": "Open",
                    "age_days": 14,
                    "subject": "API rate limits insufficient for scaled inference monitoring",
                    "description": (
                        "Their usage grew 3x since initial contract sizing. "
                        "Current rate limits cause dropped telemetry during GPU cluster "
                        "autoscaling events. Requested enterprise-tier rate limits."
                    ),
                },
                {
                    "id": "TKT-7142",
                    "severity": "High",
                    "status": "Open",
                    "age_days": 21,
                    "subject": "SSO integration broken after their Entra ID migration",
                    "description": (
                        "OpenAI migrated identity providers during restructuring. "
                        "Our SSO connector hasn't been updated. Their security team "
                        "requires resolution before next audit cycle."
                    ),
                },
                {
                    "id": "TKT-7098",
                    "severity": "Medium",
                    "status": "Open",
                    "age_days": 30,
                    "subject": "Custom dashboard export failing for datasets >500k rows",
                    "description": (
                        "Their data science team needs large exports for internal "
                        "cost modeling. Currently timing out. Workaround is manual "
                        "pagination which they describe as 'unacceptable at this scale.'"
                    ),
                },
            ],
        },
    }
    return tickets.get(account_id, {"error": f"No support tickets for {account_id}"})
