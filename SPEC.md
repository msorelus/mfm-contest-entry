# MFM Contest Orchestrator — Implementation Spec v2

**Last updated:** 2026-04-02  
**Status:** Implementation-ready  
**Spec version:** 2.0 (all design decisions locked, API updated to GA)

---

## Problem Recap

CSMs in transaction-based businesses catch churn risk too late. Weekly transaction volume drops are early-warning signals, but surfacing them requires manual analysis across forecasting data, CRM records, and external business context. No single tool ties it all together with actionable recommendations.

## Solution: Proactive Churn Detection via Magentic Orchestration

A **time-triggered multi-agent system** built on the **Microsoft Agent Framework (Magentic Orchestration)** that runs weekly to:

1. Detect meaningful transaction volume declines per account
2. Enrich decline signals with CRM + external context
3. Generate a concise, actionable report for the CSM

Reference: [Magentic Orchestration Docs](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic?pivots=programming-language-python)

---

## Design Decisions (LOCKED)

| # | Decision | Choice | Rationale |
|---|----------|--------|-----------|
| 1 | **Data source** | **Synthetic CSV** | Fast, controllable narrative, reproducible results. No external dependency. |
| 2 | **CRM integration** | **Mock API** (Python function tools) | MSX MCP is interactive-only. Mock is reliable for demo. Frame as "pluggable data source." |
| 3 | **Forecasting model** | **statsmodels** (ARIMA / Holt-Winters) | Confirmed available in Code Interpreter sandbox. Simpler = more explainable. |
| 4 | **Delivery channel** | **Teams Adaptive Card** (via webhook) | High visual impact, no SDK needed — just HTTP POST. |
| 5 | **Demo scope** | **Single account deep-dive** | Shows depth of investigation, orchestration thinking, and quality of output. |
| 6 | **Human-in-the-loop** | **Yes — enable plan review** | Lets judges see Magentic's planning/delegation in action. Huge differentiator. |
| 7 | **Demo format** | **Recorded** (but built for live) | Record a clean run. System must be capable of live execution. |

---

## Architecture

```
                    ┌──────────────────────────┐
                    │   Time Trigger (Weekly)   │
                    │  (Azure Function / Cron)  │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │   Magentic Manager Agent  │
                    │  (Orchestrator / Planner) │
                    │  [Human-in-the-loop plan  │
                    │   review ENABLED]         │
                    └────────────┬─────────────┘
                                 │
              ┌──────────────────┼──────────────────┐
              │                  │                   │
              ▼                  ▼                   ▼
   ┌──────────────────┐ ┌───────────────────┐ ┌──────────────────┐
   │ Forecast Analyst  │ │ CRM Intelligence  │ │ Context Research │
   │     Agent         │ │     Agent         │ │     Agent        │
   │                   │ │                   │ │                  │
   │ Tool: Code        │ │ Tool: Mock CRM    │ │ Tool: Web Search │
   │   Interpreter     │ │   function tools  │ │   (Bing Ground.) │
   │ (statsmodels,     │ │                   │ │                  │
   │  pandas, numpy)   │ │                   │ │                  │
   └────────┬─────────┘ └────────┬──────────┘ └────────┬─────────┘
              │                  │                   │
              └──────────────────┼──────────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │   Report Generator Agent  │
                    │                          │
                    │ • Synthesize all signals  │
                    │ • Risk score + rationale  │
                    │ • Next-best-action recs   │
                    │ • CSM-friendly language   │
                    └──────────────────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │   Output: Churn Risk     │
                    │   Report (per account)   │
                    │   → Teams Adaptive Card  │
                    └──────────────────────────┘
```

### Why Magentic Orchestration?

The workflow isn't a fixed pipeline. The Magentic manager dynamically decides investigation order based on context — e.g., "this account needs more CRM digging" or "the forecast is ambiguous, research external factors first." The manager plans, delegates, tracks progress, and replans if the investigation stalls. This is exactly what the Magentic pattern is designed for.

---

## Project Structure

```
mfm-contest-orchestrator/
├── SPEC.md                          # This file
├── FEASIBILITY.md                   # Feasibility analysis
├── context.md                       # Contest submission blurb
├── README.md                        # Setup & run instructions
├── pyproject.toml                   # Python project config
├── .env.example                     # Environment variable template
├── .gitignore
│
├── src/
│   ├── __init__.py
│   ├── main.py                      # Entry point — run investigation
│   ├── config.py                    # Settings via load_settings / env vars
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── manager.py               # Magentic Manager Agent definition
│   │   ├── forecast_analyst.py      # Forecast Analyst Agent + prompts
│   │   ├── crm_intelligence.py      # CRM Intelligence Agent + prompts
│   │   ├── context_researcher.py    # Context Research Agent + prompts
│   │   └── report_generator.py      # Report Generator Agent + prompts
│   │
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── crm_mock.py              # Mock CRM function tools
│   │   └── data_loader.py           # Load + format transaction CSV
│   │
│   ├── workflows/
│   │   ├── __init__.py
│   │   └── churn_investigation.py   # MagenticBuilder wiring + run loop
│   │
│   └── delivery/
│       ├── __init__.py
│       ├── teams_card.py            # Adaptive Card builder + webhook POST
│       └── card_template.json       # Adaptive Card JSON template
│
├── data/
│   ├── transactions.csv             # Synthetic transaction volumes
│   └── accounts.json                # Synthetic account metadata
│
└── tests/
    ├── __init__.py
    ├── test_forecast.py             # Verify forecast agent output shape
    ├── test_crm_mock.py             # Verify mock tools return expected data
    └── test_card_builder.py         # Verify Adaptive Card JSON output
```

---

## Configuration

### `.env.example`

```bash
# --- Azure Foundry ---
FOUNDRY_PROJECT_ENDPOINT=https://<your-project>.services.ai.azure.com
FOUNDRY_MODEL=gpt-5.3-codex

# --- Bing Grounding (for Context Research Agent) ---
# Connected via AI Foundry project — no separate key needed
# Requires: Grounding with Bing Search resource in same resource group

# --- Teams Delivery ---
TEAMS_WEBHOOK_URL=https://your-org.webhook.office.com/webhookb2/...

# --- Investigation Thresholds ---
DEVIATION_THRESHOLD_PCT=15.0       # Flag accounts with >15% decline
CONFIDENCE_THRESHOLD=0.80          # Minimum statistical confidence
LOOKBACK_WEEKS=26                  # Weeks of history for forecasting

# --- Magentic Orchestration ---
MAX_ROUND_COUNT=10                 # Max orchestration rounds per account
MAX_STALL_COUNT=3                  # Max stalls before reset
MAX_RESET_COUNT=2                  # Max resets before abort
```

---

## Agent Definitions

### 1. Magentic Manager Agent

| Field | Value |
|-------|-------|
| **Role** | Orchestrator / Planner |
| **Responsibility** | Receives flagged account, plans investigation, dynamically selects which agent acts next, tracks progress, handles stalls/resets |
| **Framework** | `MagenticBuilder` with `enable_plan_review=True` |
| **Config** | `max_round_count=10`, `max_stall_count=3`, `max_reset_count=2` |

**System Instructions:**
```
You are a Customer Success investigation coordinator. Your team of specialists 
will help you assess churn risk for a flagged customer account.

Your team:
- ForecastAnalyst: Runs statistical analysis on transaction volume data using 
  Code Interpreter. Ask them to analyze trends, forecast expected volumes, and 
  quantify deviations with confidence intervals.
- CRMIntelligence: Retrieves internal account data — contract dates, health 
  scores, engagement history, support tickets. Ask them to pull a complete 
  account profile.
- ContextResearcher: Searches the web for external signals — company news, 
  industry trends, competitive moves. Ask them to find anything that explains 
  the volume decline.
- ReportGenerator: Synthesizes all findings into a final churn risk report 
  with risk score, rationale, and recommended next-best-actions.

Investigation protocol:
1. Start with ForecastAnalyst to quantify the decline statistically.
2. In parallel or next, ask CRMIntelligence for internal context and 
   ContextResearcher for external signals.
3. Once all three intelligence streams have reported, ask ReportGenerator 
   to synthesize the final report.
4. Review the report for completeness. If gaps exist, send agents back for 
   more detail.
5. When the report is comprehensive and actionable, finalize.

Be efficient. Most investigations should complete in 5-7 rounds.
```

### 2. Forecast Analyst Agent

| Field | Value |
|-------|-------|
| **Role** | Deterministic analytics + statistical flagging |
| **Description** | "Specialist in time-series forecasting and statistical anomaly detection for transaction volume data" |
| **Tools** | Code Interpreter (pandas, statsmodels, numpy, matplotlib) |

**System Instructions:**
```
You are a quantitative analyst specializing in time-series forecasting for 
transaction volume data. You use Code Interpreter to run statistical analyses.

When asked to analyze an account's transaction volume:

1. Parse the provided CSV data using pandas
2. Fit a forecasting model using statsmodels:
   - Primary: Holt-Winters Exponential Smoothing (additive trend, additive seasonality)
   - Fallback: ARIMA(1,1,1) if Holt-Winters fails to converge
3. Generate a forecast for the most recent period
4. Calculate:
   - Deviation % = (actual - predicted) / predicted * 100
   - Statistical confidence using prediction intervals
   - Trend direction (declining/stable/growing)
   - Number of consecutive weeks declining
5. Create a visualization showing actual vs. predicted with confidence bands
6. Return your findings as structured JSON

Always show your statistical reasoning. Include the model parameters you chose 
and why. CSMs need to trust these numbers — be precise and transparent.

Output format:
{
  "account_id": "...",
  "actual_volume": ...,
  "predicted_volume": ...,
  "deviation_pct": ...,
  "confidence": ...,
  "trend_direction": "declining|stable|growing",
  "weeks_declining": ...,
  "model_used": "holt_winters|arima",
  "analysis_summary": "..."
}
```

**Data Strategy:** Transaction CSV is embedded inline in the task prompt as a
markdown table or CSV block. For our single-account demo, this is <50 rows
(26 weeks of data) — well within prompt limits. No file upload needed.

### 3. CRM Intelligence Agent

| Field | Value |
|-------|-------|
| **Role** | Account context from internal systems |
| **Description** | "Specialist in retrieving and summarizing CRM/account data to provide business context for flagged accounts" |
| **Tools** | Custom function tools: `get_account_profile()`, `get_engagement_history()`, `get_support_tickets()` |

**System Instructions:**
```
You are a CRM specialist who retrieves and interprets internal account data. 
You have access to the following tools:

- get_account_profile(account_id): Returns account metadata including contract 
  dates, deal size, health score, industry, and CSM assignment
- get_engagement_history(account_id): Returns recent meetings, emails, and 
  interactions with timeline
- get_support_tickets(account_id): Returns open and recent support tickets 
  with severity and status

When investigating an account:
1. Pull the full account profile first
2. Get engagement history to assess relationship health
3. Check support tickets for unresolved issues
4. Synthesize into a clear narrative:
   - When does the contract renew? How urgent is the timeline?
   - Has engagement frequency changed recently?
   - Are there unresolved support issues that could drive churn?
   - What did the CSM last note about this account?

Be specific about dates, numbers, and timelines. The investigation team 
needs concrete facts, not vague summaries.
```

### 4. Context Research Agent

| Field | Value |
|-------|-------|
| **Role** | External signal enrichment |
| **Description** | "Specialist in researching external business context — industry news, company events, and market signals that may explain transaction volume changes" |
| **Tools** | Web Search (Bing Grounding via `client.get_web_search_tool()`) |

**System Instructions:**
```
You are a business intelligence researcher who finds external context to 
explain changes in a company's transaction behavior. You have web search 
access via Bing.

When researching a flagged company:

1. Search for recent company news (past 3 months):
   - Layoffs, restructuring, or cost-cutting announcements
   - M&A activity (acquiring or being acquired)
   - Leadership changes (CEO, CTO, CFO turnover)
   - Earnings reports or financial warnings
2. Search for industry trends:
   - Sector-wide spending patterns
   - Regulatory changes affecting the vertical
   - Economic headwinds for the industry
3. Search for competitive dynamics:
   - Has a competitor launched a competing product?
   - Industry analyst reports on market shifts

For each finding, include:
- The specific signal and its source (publication, date)
- How it might explain the transaction volume decline
- Confidence in the connection (direct cause vs. possible factor)

Cite your sources. Do not speculate beyond what you find. If you find nothing 
significant, say so — that's useful information too.
```

### 5. Report Generator Agent

| Field | Value |
|-------|-------|
| **Role** | Synthesis and recommendation |
| **Description** | "Specialist in synthesizing analytical signals, CRM data, and external context into concise, actionable churn risk reports for Customer Success Managers" |
| **Tools** | None (pure LLM reasoning + structured output) |

**System Instructions:**
```
You are a Customer Success strategist who synthesizes investigation findings 
into clear, actionable churn risk reports. Your audience is a busy CSM who 
needs to act quickly.

You will receive findings from three sources:
- ForecastAnalyst: Statistical deviation data with confidence scores
- CRMIntelligence: Internal account context (contracts, engagement, tickets)
- ContextResearcher: External signals (news, industry trends)

Your job:
1. Assign a composite risk level: Low | Medium | High | Critical
   - Low: <10% deviation, no concerning CRM/external signals
   - Medium: 10-20% deviation OR concerning CRM signals
   - High: >20% deviation AND concerning CRM/external signals
   - Critical: >30% deviation AND imminent contract renewal (<90 days)

2. Write a 2-3 sentence rationale connecting ALL the signals into a coherent 
   story. Don't just list facts — tell the CSM WHY this account is at risk.

3. Propose exactly 3 prioritized next-best-actions:
   - Action 1: Most urgent (address the root cause)
   - Action 2: Relationship repair (engagement-based)
   - Action 3: Strategic (longer-term retention play)
   
   Each action should be specific and calendar-aware (e.g., "within 2 weeks", 
   "before June 30 renewal").

4. Format the output as structured JSON matching the report schema.

Be concise, specific, and action-oriented. No jargon. No hedging.
```

---

## Custom Function Tools (CRM Mock)

These Python functions serve as the CRM Intelligence Agent's tools. In production,
they would wrap Dynamics 365 / Dataverse REST API calls. For the contest demo,
they return realistic synthetic data.

```python
from typing import Annotated

def get_account_profile(
    account_id: Annotated[str, "The account ID to retrieve profile for"]
) -> dict:
    """Retrieve account profile including contract dates, health score, and metadata."""
    # Mock data — replace with Dataverse REST API in production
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
            "csm_notes": "Customer expressed concerns about pricing in Feb QBR. "
                         "Asked about competitor capabilities. Sentiment was cautious.",
            "account_tier": "Enterprise",
            "days_to_renewal": 89
        }
    }
    return accounts.get(account_id, {"error": f"Account {account_id} not found"})

def get_engagement_history(
    account_id: Annotated[str, "The account ID to retrieve engagement history for"]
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
                {"date": "2026-02-10", "type": "QBR", "notes": "Pricing concerns raised"},
                {"date": "2026-01-15", "type": "Exec meeting", "notes": "Discussed roadmap"},
                {"date": "2025-12-20", "type": "Support escalation", "notes": "Outage incident"}
            ]
        }
    }
    return history.get(account_id, {"error": f"No history for {account_id}"})

def get_support_tickets(
    account_id: Annotated[str, "The account ID to retrieve support tickets for"]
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
                {"id": "TKT-4521", "severity": "Critical", "status": "Open",
                 "age_days": 12, "subject": "API latency exceeding SLA thresholds",
                 "description": "P95 latency >500ms since March migration"},
                {"id": "TKT-4498", "severity": "High", "status": "Open",
                 "age_days": 18, "subject": "Report export failing for large datasets"},
                {"id": "TKT-4455", "severity": "Medium", "status": "Open",
                 "age_days": 25, "subject": "Dashboard timezone display incorrect"}
            ]
        }
    }
    return tickets.get(account_id, {"error": f"No tickets for {account_id}"})
```

---

## Execution Flow

```
[Weekly Trigger / Manual CLI Run]
       │
       ▼
┌─────────────────────────────────────────────┐
│ 1. LOAD DATA                                │
│    Read transactions.csv + accounts.json    │
│    Format as inline data for agent prompts  │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│ 2. CONSTRUCT INVESTIGATION TASK             │
│    Build task prompt with account ID,       │
│    transaction data, and investigation      │
│    instructions for the Magentic manager    │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│ 3. MAGENTIC INVESTIGATION LOOP              │
│    (with human-in-the-loop plan review)     │
│                                             │
│    Manager receives task                    │
│    ├─► Manager creates investigation plan   │
│    ├─► [PLAN REVIEW: human approves/edits]  │
│    ├─► ForecastAnalyst: statistical analysis│
│    ├─► CRMIntelligence: account context     │
│    ├─► ContextResearcher: external signals  │
│    ├─► Manager reviews progress             │
│    ├─► ReportGenerator: synthesize report   │
│    └─► Manager validates completeness       │
│                                             │
│    Error handling:                          │
│    • Agent timeout → manager skips + notes  │
│    • Stall detected → manager replans       │
│    • Max resets → abort with partial report  │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────┐
│ 4. DELIVERY                                 │
│    Extract final report from workflow output │
│    Build Adaptive Card JSON from report     │
│    POST to Teams webhook                    │
│    Log to console for demo visibility       │
└─────────────────────────────────────────────┘
```

---

## Tech Stack (Locked)

| Layer               | Technology                                               |
|---------------------|----------------------------------------------------------|
| Orchestration       | Microsoft Agent Framework — Magentic Orchestration       |
| Model Backend       | Azure OpenAI GPT-5.3-codex via `FoundryChatClient`       |
| Forecasting         | statsmodels (Holt-Winters / ARIMA) via Code Interpreter  |
| Data Store          | Synthetic CSV (transactions) + JSON (accounts)           |
| CRM Integration     | Mock Python function tools (pluggable for production)    |
| External Context    | Bing Grounding via `client.get_web_search_tool()`        |
| Trigger             | Manual CLI (Azure Functions Timer for production)        |
| Delivery            | Teams Adaptive Card via Incoming Webhook                 |
| Language            | Python 3.10+                                             |
| Package             | `agent-framework` (1.0.0 GA + sub-packages)             |

---

## Data Model

### Input: `data/transactions.csv`

Synthetic dataset — 1 account × 26 weeks with intentional decline pattern:

```csv
account_id,week_ending,transaction_count,transaction_value
ACCT-001,2025-10-05,1580,395000
ACCT-001,2025-10-12,1610,402500
ACCT-001,2025-10-19,1595,398750
...
ACCT-001,2026-03-22,1280,320000
ACCT-001,2026-03-29,1240,310000
```

**Pattern:** Stable ~1550-1650 range for first 18 weeks, then 4-week decline
to ~1240 (≈24% below forecast). This gives the Forecast Analyst a clear
signal to detect with high confidence.

### Input: `data/accounts.json`

```json
[
  {
    "account_id": "ACCT-001",
    "account_name": "Contoso Ltd",
    "industry": "Financial Services",
    "csm": "Jordan Rivera"
  }
]
```

### Output: Churn Risk Report (per account)

```json
{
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
    "model_used": "holt_winters"
  },
  "crm_context": {
    "contract_renewal": "2026-06-30",
    "days_to_renewal": 89,
    "last_csm_meeting": "2026-02-10",
    "open_support_tickets": 3,
    "critical_tickets": 1,
    "health_score": 45,
    "nps_score": 6,
    "nps_trend": "declining"
  },
  "external_context": [
    "Contoso announced Q4 cost-cutting measures (Reuters, Mar 2026)",
    "Industry-wide SaaS spending contraction in financial sector"
  ],
  "recommendations": [
    "Schedule executive business review within 2 weeks — address API latency (TKT-4521) and pricing concerns raised in Feb QBR",
    "Resolve all 3 open support tickets before renewal conversation — 2 SLA breaches in 90 days is eroding trust",
    "Prepare renewal risk mitigation plan with value realization data — renewal in 89 days with declining NPS (8→6)"
  ],
  "rationale": "Transaction volume has declined 24.8% vs forecast over 4 consecutive weeks (92% confidence), coinciding with publicly announced cost-cutting at Contoso. Contract renewal in 89 days with deteriorating health score (45), declining NPS (8→6), and 3 unresolved support tickets including a critical API latency issue. Engagement has dropped from 5 meetings/quarter to 2. Immediate proactive engagement recommended."
}
```

---

## Code Skeleton (Updated for Agent Framework 1.0 GA)

```python
import os
import asyncio
import json
from typing import cast, Annotated

from agent_framework import Agent, AgentResponseUpdate, Message, WorkflowEvent
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import (
    MagenticBuilder,
    MagenticPlanReviewRequest,
    MagenticPlanReviewResponse,
    MagenticProgressLedger,
)
from azure.identity.aio import AzureCliCredential

# --- Custom CRM function tools (from src/tools/crm_mock.py) ---
from tools.crm_mock import get_account_profile, get_engagement_history, get_support_tickets


async def main():
    credential = AzureCliCredential()

    # --- Client setup (Foundry project inference) ---
    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["FOUNDRY_MODEL"],
        credential=credential,
    )

    # --- Agent definitions ---
    forecast_agent = Agent(
        name="ForecastAnalyst",
        description="Specialist in time-series forecasting and statistical anomaly detection for transaction volume data",
        instructions=FORECAST_ANALYST_INSTRUCTIONS,  # Full prompt from Agent Definitions section
        client=client,
        tools=[client.get_code_interpreter_tool()],
    )

    crm_agent = Agent(
        name="CRMIntelligence",
        description="Specialist in retrieving and summarizing CRM/account data to provide business context",
        instructions=CRM_INTELLIGENCE_INSTRUCTIONS,
        client=client,
        tools=[get_account_profile, get_engagement_history, get_support_tickets],
    )

    context_agent = Agent(
        name="ContextResearcher",
        description="Specialist in researching external business context — news, industry trends, market signals",
        instructions=CONTEXT_RESEARCHER_INSTRUCTIONS,
        client=client,
        tools=[client.get_web_search_tool()],
    )

    report_agent = Agent(
        name="ReportGenerator",
        description="Specialist in synthesizing signals into actionable churn risk reports for CSMs",
        instructions=REPORT_GENERATOR_INSTRUCTIONS,
        client=client,
    )

    manager_agent = Agent(
        name="ChurnRiskManager",
        description="Orchestrator that coordinates churn risk investigation across specialist agents",
        instructions=MANAGER_INSTRUCTIONS,
        client=client,
    )

    # --- Build Magentic workflow with human-in-the-loop ---
    workflow = MagenticBuilder(
        participants=[forecast_agent, crm_agent, context_agent, report_agent],
        intermediate_outputs=True,
        enable_plan_review=True,
        manager_agent=manager_agent,
        max_round_count=int(os.environ.get("MAX_ROUND_COUNT", "10")),
        max_stall_count=int(os.environ.get("MAX_STALL_COUNT", "3")),
        max_reset_count=int(os.environ.get("MAX_RESET_COUNT", "2")),
    ).build()

    # --- Load transaction data and construct task ---
    transaction_data = load_transaction_csv("data/transactions.csv")

    task = f"""
    Investigate churn risk for account ACCT-001 (Contoso Ltd).

    Transaction volume data (weekly, last 26 weeks):
    {transaction_data}

    This account has been flagged for significant transaction volume decline.
    Coordinate your team to:
    1. Statistically analyze the decline (ForecastAnalyst)
    2. Pull internal account context (CRMIntelligence)
    3. Research external factors (ContextResearcher)
    4. Produce a comprehensive churn risk report (ReportGenerator)
    """

    # --- Run with streaming + plan review ---
    last_message_id = None
    output_event = None

    async for event in workflow.run(task, stream=True):
        if event.type == "output" and isinstance(event.data, AgentResponseUpdate):
            message_id = event.data.message_id
            if message_id != last_message_id:
                if last_message_id is not None:
                    print("\n")
                print(f"🤖 {event.executor_id}:", end=" ", flush=True)
                last_message_id = message_id
            print(event.data, end="", flush=True)

        elif event.type == "magentic_orchestrator":
            if isinstance(event.data.content, Message):
                print(f"\n📋 [Plan Review] Manager's plan:\n{event.data.content.text}")
                # In demo: auto-approve. In production: await human input.
                user_input = input("\nApprove plan? (yes/edit/reject): ")
                # Handle plan review response...

            elif isinstance(event.data.content, MagenticProgressLedger):
                print(f"\n📊 [Progress] {json.dumps(event.data.content.to_dict(), indent=2)}")

        elif event.type == "output":
            output_event = event

    # --- Extract final report and deliver ---
    output_messages = cast(list[Message], output_event.data)
    final_report = output_messages[-1].text

    print(f"\n\n{'='*60}")
    print("📄 FINAL CHURN RISK REPORT")
    print(f"{'='*60}")
    print(final_report)

    # --- Send to Teams ---
    # send_teams_adaptive_card(final_report, os.environ["TEAMS_WEBHOOK_URL"])


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Teams Adaptive Card Template (Sketch)

```json
{
  "type": "AdaptiveCard",
  "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
  "version": "1.5",
  "body": [
    {
      "type": "ColumnSet",
      "columns": [
        {
          "type": "Column",
          "width": "auto",
          "items": [
            {
              "type": "TextBlock",
              "text": "⚠️",
              "size": "ExtraLarge"
            }
          ]
        },
        {
          "type": "Column",
          "width": "stretch",
          "items": [
            {
              "type": "TextBlock",
              "text": "Churn Risk Alert: ${account_name}",
              "weight": "Bolder",
              "size": "Large"
            },
            {
              "type": "TextBlock",
              "text": "Risk Level: **${risk_level}** (Score: ${risk_score}/100)",
              "spacing": "None",
              "color": "Attention"
            }
          ]
        }
      ]
    },
    {
      "type": "FactSet",
      "facts": [
        { "title": "Volume Deviation", "value": "${deviation_pct}% vs forecast" },
        { "title": "Weeks Declining", "value": "${weeks_declining}" },
        { "title": "Confidence", "value": "${confidence}%" },
        { "title": "Contract Renewal", "value": "${contract_renewal} (${days_to_renewal} days)" },
        { "title": "Health Score", "value": "${health_score}/100" },
        { "title": "Open Tickets", "value": "${open_tickets} (${critical_tickets} critical)" }
      ]
    },
    {
      "type": "TextBlock",
      "text": "**Analysis**",
      "weight": "Bolder",
      "spacing": "Medium"
    },
    {
      "type": "TextBlock",
      "text": "${rationale}",
      "wrap": true
    },
    {
      "type": "TextBlock",
      "text": "**Recommended Actions**",
      "weight": "Bolder",
      "spacing": "Medium"
    },
    {
      "type": "TextBlock",
      "text": "1. ${recommendation_1}\n2. ${recommendation_2}\n3. ${recommendation_3}",
      "wrap": true
    }
  ],
  "actions": [
    {
      "type": "Action.OpenUrl",
      "title": "Open in CRM",
      "url": "https://crm.example.com/accounts/${account_id}"
    },
    {
      "type": "Action.OpenUrl",
      "title": "Schedule Meeting",
      "url": "https://outlook.office.com/calendar/compose?subject=EBR: ${account_name}"
    }
  ]
}
```

---

## Demo Narrative

### What Judges See (Single-Account Deep Dive)

```
DEMO FLOW (~5 minutes)

1. SETUP (30 sec)
   "We built a proactive churn detection system using Magentic Orchestration.
   It runs weekly, analyzing transaction patterns and coordinating AI agents
   to investigate flagged accounts."

2. TRIGGER (15 sec)
   Run: python src/main.py
   Show: System loading transaction data, identifying ACCT-001 as flagged.

3. PLAN REVIEW — THE MONEY SHOT (60 sec)
   Show: Magentic Manager creates an investigation plan
   Show: Human-in-the-loop plan review (approve the plan)
   Narrate: "The manager dynamically plans the investigation. This isn't
   a hardcoded pipeline — it adapts based on what it finds."

4. AGENT ORCHESTRATION (90 sec)
   Show: Streaming output as each agent works:
   - ForecastAnalyst: "Running Holt-Winters model... 24.8% deviation detected"
   - CRMIntelligence: "Contract renews in 89 days, 3 open tickets..."
   - ContextResearcher: "Found: Contoso cost-cutting announcement..."
   - Manager: Reviews progress, delegates to ReportGenerator
   Narrate: "Each agent is a specialist. The manager coordinates, tracks
   progress, and would replan if something stalled."

5. FINAL REPORT (45 sec)
   Show: Structured report with risk score, rationale, recommendations
   Narrate: "The report connects statistical signals, internal data, and
   external context into a story with specific, actionable next steps."

6. TEAMS DELIVERY (30 sec)
   Show: Adaptive Card appearing in Teams channel
   Narrate: "The CSM gets this in Teams with one-click actions — schedule
   a meeting, open the CRM record. No manual analysis needed."

7. DIFFERENTIATORS (30 sec)
   "This is hybrid AI — deterministic ML for forecasting, LLMs for
   interpretation. Magentic orchestration for dynamic planning, not a
   fixed pipeline. And every recommendation is grounded in data with
   cited sources."
```

---

## Error Handling Strategy

| Scenario | Handling |
|----------|----------|
| Agent timeout (Code Interpreter slow) | Magentic stall detection → manager replans after `max_stall_count` |
| Web search returns no results | Context agent reports "no significant external signals found" — valid finding |
| Code Interpreter package missing | Forecast agent falls back to simpler pandas-based trend calculation |
| Manager exceeds `max_round_count` | Workflow completes with partial report, flagged as incomplete |
| Manager exceeds `max_reset_count` | Workflow aborts. Log error. Fallback: generate report from whatever data was collected |
| Teams webhook fails | Log report to console + save as JSON file. Alert on webhook failure. |
| Invalid account ID in CRM mock | Tool returns `{"error": "..."}` — agent interprets and reports gap |

---

## Build Phases

```
Phase 1: Foundation                    ◄── START HERE
├── Init git repo + pyproject.toml
├── Create project folder structure
├── Set up .env + config.py
├── Generate synthetic CSV dataset
├── pip install agent-framework + sub-packages
└── Verify FoundryChatClient connects to Azure

Phase 2: Core Agents
├── Implement Forecast Analyst + test with Code Interpreter
├── Implement CRM Intelligence + mock function tools
├── Implement Report Generator (pure LLM)
└── Test each agent standalone (single-turn runs)

Phase 3: Orchestration
├── Wire up MagenticBuilder with all agents
├── Implement human-in-the-loop plan review
├── Tune manager instructions (expect 2-3 iterations)
├── End-to-end investigation run
└── Verify output quality + report format

Phase 4: External Integration
├── Provision Bing Grounding resource in Azure
├── Connect to AI Foundry project
├── Implement Context Research Agent with web search
└── Integration test (full pipeline with web search)

Phase 5: Delivery + Demo
├── Build Adaptive Card template
├── Implement Teams webhook delivery
├── Create demo script + rehearse
├── Record clean demo run
└── Polish console output for live fallback
```

---

## Contest Differentiators

- **Hybrid AI**: Deterministic ML (statsmodels forecasting) + LLM reasoning (interpretation) — not "just an LLM wrapper"
- **Magentic Orchestration**: Dynamic agent coordination with planning, not a hardcoded pipeline. Human-in-the-loop plan review shows the intelligence.
- **Explainability**: Statistical confidence intervals + cited external sources = trustworthy output
- **Actionable output**: Not just "risk detected" — concrete next-best-actions with timelines and CRM context
- **Production-ready pattern**: Pluggable data sources (mock → real CRM), time-triggered architecture, Teams delivery

---

## Dependencies

```toml
[project]
name = "mfm-contest-orchestrator"
requires-python = ">=3.10"
dependencies = [
    "agent-framework",
    "agent-framework-foundry",
    "agent-framework-orchestrations",
    "azure-identity",
    "httpx",
    "python-dotenv",
]

[project.optional-dependencies]
dev = [
    "pytest",
    "pytest-asyncio",
]
```
