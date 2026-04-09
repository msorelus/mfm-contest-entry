# MFM Contest Orchestrator

**Proactive churn detection via Magentic multi-agent orchestration.**

A multi-agent AI system that monitors weekly transaction volumes, investigates flagged accounts through coordinated specialist agents, and delivers actionable churn risk reports with Teams Adaptive Cards. Built on Microsoft Agent Framework's Magentic Orchestration (plan-review pattern).

---

## 🎯 What It Does

Given an account with declining transaction volume, the system:

1. **Detects** statistical anomalies in transaction data (trend, slope, deviation)
2. **Enriches** with CRM context (health scores, support tickets, engagement)
3. **Researches** external signals (industry news, competitor moves via Bing)
4. **Synthesizes** a comprehensive risk report with score + 3 actionable recommendations
5. **Delivers** a polished Teams Adaptive Card to the CSM's channel

## 🏗️ Architecture

```
                    ┌─────────────────────────────┐
                    │     Magentic Manager         │
                    │  (plan-review orchestrator)  │
                    └──────────┬──────────────────┘
                               │
              ┌────────────────┼────────────────┐
              │                │                │
    ┌─────────▼──────┐ ┌──────▼───────┐ ┌──────▼──────────┐
    │ ForecastAnalyst │ │CRMIntelligence│ │ContextResearcher│
    │  (pure LLM)    │ │ (CRM tools)   │ │ (Bing search)   │
    │  interprets     │ │  account data  │ │ external signals│
    │  pre-computed   │ │  engagement    │ │ news, industry  │
    │  statistics     │ │  support tix   │ │ competitors     │
    └────────┬───────┘ └──────┬────────┘ └──────┬──────────┘
             │                │                 │
             └────────────────┼─────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │  ReportGenerator   │
                    │  (JSON synthesis)  │
                    │  risk score 0-100  │
                    │  3 recommendations │
                    └─────────┬─────────┘
                              │
                    ┌─────────▼─────────┐
                    │  Teams Adaptive    │
                    │  Card Delivery     │
                    │  (via Workflows)   │
                    └───────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Azure CLI (`az login` authenticated)
- Azure Foundry project with a model deployed (gpt-5.3-codex)
- Bing Grounding connection in Foundry (for web search)

### Setup

```bash
# 1. Clone and install
git clone <repo-url>
cd mfm-contest-orchestrator
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 2. Configure environment
cp .env.example .env
# Edit .env — see Configuration section below

# 3. Set Azure subscription (if multi-subscription)
az account set --subscription <your-subscription-id>

# 4. Run an investigation (interactive — you approve the plan)
python -m src.main

# 5. Run in auto-approve mode (for demo recording)
python -m src.main --auto

# 6. Run the Chat UI (browser-based with agent trace)
pip install -e ".[chat]"
chainlit run src/chat.py -w
```

### Chat UI

The Chainlit chat interface provides a browser-based experience where you can watch agents work in real-time:

```bash
# Requires Python 3.13 (3.14 has anyio/starlette compatibility issues)
python3.13 -m venv .venv-chat && source .venv-chat/bin/activate
pip install -e ".[chat]"
chainlit run src/chat.py --port 8080
```

Open `http://localhost:8080` — you'll see:
- **Interactive plan review** — approve or revise the investigation plan with buttons
- **Agent trace steps** — each agent appears as an expandable step inline in the chat
- **Tool call visibility** — CRM tool calls nest inside agent steps
- **Streaming output** — watch agents think in real-time
- **Final report** — risk summary with downloadable JSON + Teams delivery status

### Configuration (.env)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FOUNDRY_PROJECT_ENDPOINT` | ✅ Yes | — | Azure Foundry project endpoint URL |
| `FOUNDRY_MODEL` | No | `gpt-5.3-codex` | Deployed model name |
| `TEAMS_WEBHOOK_URL` | No | — | Teams Workflows webhook URL (see Teams Setup) |
| `DEVIATION_THRESHOLD_PCT` | No | `15.0` | Minimum % deviation to flag |
| `CONFIDENCE_THRESHOLD` | No | `0.80` | Minimum confidence for alerts |
| `LOOKBACK_WEEKS` | No | `26` | Weeks of transaction history to analyze |
| `MAX_ROUND_COUNT` | No | `15` | Max orchestrator rounds before termination |
| `MAX_STALL_COUNT` | No | `3` | Max stall rounds |
| `MAX_RESET_COUNT` | No | `3` | Max orchestrator resets |

### Teams Webhook Setup

The legacy "Incoming Webhook" connector was retired Dec 31, 2025. Use the **Workflows app** instead:

1. Open Teams → go to the target channel
2. Click **+** (Manage apps) → search **Workflows**
3. Select **"Post to a channel when a webhook request is received"**
4. Name the workflow and select the target channel
5. Copy the generated webhook URL (a `powerplatform.com` URL)
6. Paste into `.env` as `TEAMS_WEBHOOK_URL`

> **Note:** Workflows webhooks return HTTP **202 Accepted** (not 200). The system handles both status codes.

## 📁 Project Structure

```
mfm-contest-orchestrator/
├── src/
│   ├── main.py                      # CLI entry point (rich terminal UI)
│   ├── chat.py                      # Chainlit chat UI entry point
│   ├── config.py                    # Settings from .env
│   ├── console.py                   # Rich-based terminal output theming
│   ├── agents/
│   │   ├── manager.py               # Orchestrator agent (delegates work)
│   │   ├── forecast_analyst.py      # Statistical trend interpreter
│   │   ├── crm_intelligence.py      # CRM data retrieval (mock tools)
│   │   ├── context_researcher.py    # External research (Bing web search)
│   │   └── report_generator.py      # Final JSON report synthesis
│   ├── tools/
│   │   ├── forecast_analysis.py     # Local pandas/numpy trend analysis
│   │   ├── crm_mock.py             # Synthetic CRM API (3 endpoints)
│   │   ├── traced.py               # Tool wrappers for chat UI tracing
│   │   └── data_loader.py          # Transaction CSV + metadata loader
│   ├── workflows/
│   │   ├── churn_investigation.py   # Magentic orchestration wiring
│   │   └── events.py               # InvestigationHandler protocol
│   └── delivery/
│       ├── teams_card.py            # Adaptive Card builder + webhook
│       ├── models.py               # Pydantic report validation
│       └── card_template.json       # Card template (v1.5, responsive)
├── data/
│   ├── transactions.csv             # 26 weeks synthetic transaction data
│   └── accounts.json                # Account metadata (Contoso Ltd)
├── tests/
│   ├── test_crm_mock.py            # CRM tool tests
│   ├── test_card_builder.py        # Card builder + JSON parser tests
│   ├── test_data_loader.py         # Data loader tests
│   └── test_chat_handler.py        # Chat handler + traced tool tests
├── output/                          # Generated reports + cards
├── .chainlit/config.toml           # Chainlit UI configuration
├── chainlit.md                     # Chat UI welcome screen
├── pyproject.toml                   # Dependencies
├── SPEC.md                          # Full implementation specification
├── FEASIBILITY.md                   # Feasibility analysis
└── .env.example                     # Environment template
```

## 🤖 Agent Details

### Manager (Orchestrator)
- **Role:** Creates investigation plan, delegates to specialists, collects results
- **Pattern:** Magentic plan-review (human approves plan before execution)
- **Tools:** None — delegates via orchestration messages

### ForecastAnalyst
- **Role:** Interprets pre-computed statistical analysis
- **Tools:** None (analysis is pre-computed by `forecast_analysis.py` and embedded in task prompt)
- **Output:** Trend severity, trajectory assessment, 4-8 week outlook
- **Key stats produced:** deviation %, weekly slope, consecutive declining weeks, peak-to-current drop

### CRMIntelligence
- **Role:** Retrieves internal account context from CRM
- **Tools:** `get_account_profile`, `get_engagement_history`, `get_support_tickets`
- **Output:** Contract/renewal info, health score, engagement trends, open tickets, CSM notes
- **Note:** Currently uses synthetic mock data (contest scope)

### ContextResearcher
- **Role:** Researches external business signals
- **Tools:** Bing web search (via Foundry's `get_web_search_tool()`)
- **Output:** Dated, source-backed findings on company news, industry trends, competitor moves

### ReportGenerator
- **Role:** Synthesizes all signals into a structured JSON report
- **Tools:** None (pure LLM synthesis)
- **Output:** JSON with risk_level, risk_score (0-100), forecast_deviation, crm_context, external_context, 3 recommendations, rationale

## 📊 Adaptive Card

The system delivers a polished Adaptive Card (v1.5) to Teams with:

- **Responsive layout** — `targetWidth` breakpoints for desktop and mobile
- **Risk-colored banner** — Critical (red), High (orange), Medium (blue), Low (green)
- **KPI strip** — Risk score, volume change, weeks declining, health score at a glance
- **Risk Drivers** — Full-width FactSet with all key metrics in priority order
- **External Signals** — Accent-bordered quote blocks for each signal
- **Collapsible Analysis** — Show more/less toggle for the full rationale
- **Numbered Recommendations** — Each in its own emphasis container
- **Action buttons** — Open in CRM, Schedule EBR

## ☁️ Azure Resources

### What's Deployed (Sweden Central)

| Resource | Name | Purpose |
|----------|------|---------|
| AI Foundry Project | `proj-testing-001` | Hosts model deployments + Bing grounding |
| Model Deployment | `gpt-5.3-codex` | Primary model for all agents |
| Bing Grounding | (connected) | Web search for ContextResearcher |

### Authentication

The system uses `AzureCliCredential` — authenticate via:
```bash
az login
az account set --subscription <subscription-id>
```

⚠️ **Known issue:** If you have multiple Azure subscriptions/tenants, the active subscription can get switched by other tools. Always verify with `az account show` before running.

## ⚡ Running a Demo

```bash
# Ensure correct tenant
az account set --subscription <your-sub-id>

# Run with auto-approve (no human-in-the-loop prompts)
python -m src.main --auto

# Run with human-in-the-loop (you approve the investigation plan)
python -m src.main
```

### What happens during a run:

1. **Data Load** — reads `data/transactions.csv` and `data/accounts.json`
2. **Pre-compute** — runs local statistical analysis (instant, deterministic)
3. **Plan Phase** — Manager creates investigation plan (you approve or auto-approve)
4. **Agent Execution** — 4 agents run sequentially:
   - ForecastAnalyst (~5s) — interprets statistics
   - CRMIntelligence (~15s) — pulls CRM data via 3 tool calls
   - ContextResearcher (~20s) — web search via Bing
   - ReportGenerator (~10s) — synthesizes JSON report
5. **Output** — JSON report extracted, Adaptive Card built, saved to `output/`
6. **Teams Delivery** — sends card to Workflows webhook (if configured)

**Typical run time:** 2-4 minutes end-to-end

### Terminal Output

The CLI uses [Rich](https://github.com/Textualize/rich) for polished demo-ready terminal output:
- Branded header panel with project info
- Tree-style data loading with agent progress dots + timing
- Styled report summary panel
- Delivery status footer with elapsed timer

SDK warning-level logs (e.g. orchestrator progress ledger resets) are suppressed — only actual errors are shown.

### Expected Behavior

- ✅ Runs complete successfully ~75% of the time
- ⚠️ ~25% of runs hit intermittent Azure API errors (duplicate IDs) — the orchestrator self-heals via built-in reset
- ✅ Error recovery is built in — the system exits cleanly (code 0) even on errors
- ✅ On successful runs, JSON report is extracted and Adaptive Card is generated
- 💡 If a run fails, just re-run — the next attempt usually succeeds

## 🧪 Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

Tests cover CRM mock tools, Adaptive Card builder, JSON parser, and data loader (16 tests).

## 📋 What's Implemented

### ✅ Complete (Demo-Ready)
- [x] Multi-agent orchestration (5 agents, Magentic plan-review)
- [x] Statistical trend analysis (local pandas/numpy, deterministic)
- [x] CRM data enrichment (synthetic mock — 3 tool endpoints)
- [x] External research via Bing web search (live)
- [x] Structured JSON report with risk score + 3 recommendations
- [x] Polished Adaptive Card (v1.5, responsive, risk-colored, collapsible sections)
- [x] Teams delivery via Workflows webhook (202 Accepted)
- [x] Human-in-the-loop plan approval
- [x] Auto-approve mode for recordings (`--auto`)
- [x] Rich terminal output with agent timing + progress
- [x] Chainlit chat UI with inline agent trace steps
- [x] Interactive plan approve/revise in chat
- [x] CRM tool call tracing (nested steps in chat)
- [x] Pydantic report validation
- [x] Error recovery for SDK crashes
- [x] Pre-computed analysis (eliminates Code Interpreter instability)
- [x] SDK warning log suppression for clean demo output

---

## 🗺️ Production Roadmap

This section documents what would need to change to move from the current demo (synthetic data + mocks) to a production deployment connected to real systems.

### 1. Replace CRM Mocks with Live API

**Current state:** `src/tools/crm_mock.py` returns hardcoded synthetic data for one account.

**What to change:**

| Mock Function | Production Replacement |
|--------------|----------------------|
| `get_account_profile()` | CRM REST API call (account, contract, renewal dates) |
| `get_engagement_history()` | CRM activity/engagement API (meetings, emails, CSM notes) |
| `get_support_tickets()` | CRM case/ticket API (open tickets, SLA data, escalations) |

**For Salesforce:**
- Use the [Salesforce REST API](https://developer.salesforce.com/docs/atlas.en-us.api_rest.meta/api_rest/) with OAuth 2.0 (JWT Bearer flow for server-to-server)
- Map SOQL queries to each mock function:
  - `get_account_profile` → `SELECT Id, Name, Contract_End_Date__c, ... FROM Account WHERE Id = :acctId`
  - `get_engagement_history` → `SELECT Subject, ActivityDate, ... FROM Task WHERE AccountId = :acctId`
  - `get_support_tickets` → `SELECT CaseNumber, Priority, Status, ... FROM Case WHERE AccountId = :acctId`
- Store OAuth credentials in Azure Key Vault; retrieve via `DefaultAzureCredential`

**For Dynamics 365 / Dataverse:**
- Use the [Dataverse Web API](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/webapi/overview) with `DefaultAzureCredential`
- Query entities: `accounts`, `incidents` (cases), `appointments`/`tasks` (engagement)

**For any CRM:**
- Create `src/tools/crm_client.py` implementing the same 3 function signatures
- Swap the import in `src/agents/crm_intelligence.py` — no other changes needed
- The agent instructions and orchestration are CRM-agnostic

### 2. Replace Synthetic Transaction Data

**Current state:** `data/transactions.csv` contains 26 weeks of synthetic volume data for one account.

**What to change:**
- Connect to a real data warehouse (Fabric Lakehouse, Snowflake, BigQuery, SQL)
- Replace `load_transaction_csv()` in `src/tools/data_loader.py` with a query function
- The statistical analysis in `forecast_analysis.py` works on any DataFrame with `week_ending` + `transaction_count` columns — no changes needed

**Example (Fabric Lakehouse via ODBC/Spark):**
```python
def load_transactions(account_id: str, weeks: int = 26) -> pd.DataFrame:
    query = f"""
        SELECT week_ending, transaction_count
        FROM lakehouse.dbo.weekly_volumes
        WHERE account_id = '{account_id}'
        ORDER BY week_ending DESC
        LIMIT {weeks}
    """
    return pd.read_sql(query, connection)
```

### 3. Multi-Account Batch Processing

**Current state:** Investigates a single hardcoded account (`ACCT-001`).

**What to change:**
- Add a screening step: query all accounts, run `forecast_analysis.py` on each, filter by deviation threshold
- Fan out: run `run_investigation()` for each flagged account (sequentially or with async concurrency)
- Aggregate: deliver individual cards per account, plus a summary card

### 4. Automated Scheduling

**Current state:** CLI-triggered (`python -m src.main`).

**What to change:**
- Deploy as an **Azure Function** with a Timer Trigger (e.g. every Monday 9 AM)
- Or use **Azure Logic Apps** / **Power Automate** for scheduling
- Package the current `main()` function as the Function entry point
- Store `.env` values as Function App Settings / Key Vault references

### 5. Authentication & Secrets

**Current state:** `AzureCliCredential` (requires `az login` on the machine).

**What to change:**
- Switch to `DefaultAzureCredential` (works with Managed Identity in Azure, CLI locally)
- Store all secrets (webhook URL, CRM credentials, API keys) in Azure Key Vault
- Use Managed Identity for the Function App → Key Vault access (no secrets in code)

### 6. Observability

**Current state:** Rich terminal output + file-based report logging.

**What to add:**
- Application Insights for telemetry (run duration, success rate, agent timing)
- Structured logging to Azure Monitor
- Alert rules for failed investigations or high error rates

---

## 🛠️ Technical Notes

### Why No Code Interpreter?
We initially used Azure's Code Interpreter for statistical analysis. It caused persistent crashes:
- Code Interpreter generates internal function call IDs (`fc_...`)
- The Magentic orchestrator re-sends these IDs in progress ledgers
- Azure API rejects duplicate IDs → crash → reset loop

**Solution:** Pre-compute analysis locally with pandas/numpy. Deterministic, instant, no API calls.

### SDK/Orchestrator Quirks
- The Magentic orchestrator creates "progress ledgers" after each agent completes
- These ledgers sometimes trigger 400 errors from the Azure API (duplicate item IDs)
- Built-in reset mechanism recovers automatically
- `MAX_ROUND_COUNT=15` and `MAX_RESET_COUNT=3` provide enough headroom
- Warning-level SDK logs are suppressed in `main.py` for clean demo output

### Dependencies
```
agent-framework          # Microsoft Agent Framework core
agent-framework-foundry  # Azure Foundry integration
agent-framework-orchestrations  # Magentic orchestration
azure-identity          # Azure CLI credential
httpx                   # HTTP client for Teams webhook
numpy                   # Statistical computation
pandas                  # Data manipulation
python-dotenv           # Environment configuration
rich                    # Terminal UI (panels, trees, progress)
```

---

See [SPEC.md](SPEC.md) for the full implementation specification and [FEASIBILITY.md](FEASIBILITY.md) for the feasibility analysis.
