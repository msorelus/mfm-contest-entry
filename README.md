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
5. **Delivers** a Teams Adaptive Card to the CSM's channel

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
                    └───────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Azure CLI (`az login` authenticated)
- Azure Foundry project with a model deployed (gpt-4o or gpt-5.3-codex)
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
```

### Configuration (.env)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FOUNDRY_PROJECT_ENDPOINT` | ✅ Yes | — | Azure Foundry project endpoint URL |
| `FOUNDRY_MODEL` | No | `gpt-4o` | Deployed model name |
| `TEAMS_WEBHOOK_URL` | No | — | Teams Incoming Webhook URL for card delivery |
| `DEVIATION_THRESHOLD_PCT` | No | `15.0` | Minimum % deviation to flag |
| `CONFIDENCE_THRESHOLD` | No | `0.80` | Minimum confidence for alerts |
| `LOOKBACK_WEEKS` | No | `26` | Weeks of transaction history to analyze |
| `MAX_ROUND_COUNT` | No | `15` | Max orchestrator rounds before termination |
| `MAX_STALL_COUNT` | No | `3` | Max stall rounds |
| `MAX_RESET_COUNT` | No | `3` | Max orchestrator resets |

## 📁 Project Structure

```
mfm-contest-orchestrator/
├── src/
│   ├── main.py                      # CLI entry point
│   ├── config.py                    # Settings from .env
│   ├── agents/
│   │   ├── manager.py               # Orchestrator agent (delegates work)
│   │   ├── forecast_analyst.py      # Statistical trend interpreter
│   │   ├── crm_intelligence.py      # CRM data retrieval (mock tools)
│   │   ├── context_researcher.py    # External research (Bing web search)
│   │   └── report_generator.py      # Final JSON report synthesis
│   ├── tools/
│   │   ├── forecast_analysis.py     # Local pandas/numpy trend analysis
│   │   ├── crm_mock.py             # Synthetic CRM API (3 endpoints)
│   │   └── data_loader.py          # Transaction CSV + metadata loader
│   ├── workflows/
│   │   └── churn_investigation.py   # Magentic orchestration wiring
│   └── delivery/
│       ├── teams_card.py            # Adaptive Card builder + webhook
│       └── card_template.json       # Card template with placeholders
├── data/
│   ├── transactions.csv             # 26 weeks synthetic transaction data
│   └── accounts.json                # Account metadata (Contoso Ltd)
├── tests/
│   ├── test_crm_mock.py            # CRM tool tests
│   ├── test_card_builder.py        # Card builder + JSON parser tests
│   └── test_data_loader.py         # Data loader tests
├── output/                          # Generated reports + cards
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

## 📊 Sample Output

A successful run produces:

- **Risk Score:** 81-90/100 (Critical)
- **Risk Level:** Critical
- **Key Findings:**
  - 34.93% volume decline from stable baseline
  - 8 consecutive weeks declining (-57 transactions/week)
  - Health score 45, NPS dropped 8→6
  - 1 critical support ticket, 2 SLA breaches
  - 89 days to $485k renewal
- **3 Recommendations** with owners, timelines, and success metrics
- **Teams Adaptive Card** with visual risk indicators

## ☁️ Azure Resources

### What's Deployed (Sweden Central)

| Resource | Name | Purpose |
|----------|------|---------|
| AI Foundry Project | `proj-testing-001` | Hosts model deployments + Bing grounding |
| Model Deployment | `gpt-5.3-codex` | Primary model for all agents |
| Bing Grounding | (connected) | Web search for ContextResearcher |

### What You'll See in Azure Portal

1. **AI Foundry** → your project → **Deployments** tab shows the model
2. **AI Foundry** → your project → **Connected Resources** shows Bing grounding
3. **Resource Group** → all provisioned resources for the project
4. No additional Azure resources needed (no Functions, no storage — runs locally)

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
6. **Teams Delivery** — sends card to webhook (if configured)

**Typical run time:** 2-4 minutes end-to-end

### Expected Behavior

- ✅ Runs complete successfully ~75% of the time
- ⚠️ ~25% of runs hit an intermittent Azure API error ("Duplicate item found" or "No tool output found") — this is a known SDK/orchestrator issue with function call ID management
- ✅ Error recovery is built in — the system exits cleanly (code 0) even on errors
- ✅ On successful runs, JSON report is extracted and Adaptive Card is generated
- 💡 If a run fails, just re-run — the next attempt usually succeeds

## 🧪 Tests

```bash
pytest tests/ -v
```

Tests cover CRM mock tools, Adaptive Card builder, JSON parser, and data loader.

## 📋 What's Implemented vs. Remaining

### ✅ Implemented (Demo-Ready)
- [x] Multi-agent orchestration (5 agents, Magentic plan-review)
- [x] Statistical trend analysis (local pandas/numpy, deterministic)
- [x] CRM data enrichment (synthetic mock — 3 tool endpoints)
- [x] External research via Bing web search (live)
- [x] Structured JSON report with risk score + 3 recommendations
- [x] Teams Adaptive Card template + builder
- [x] Human-in-the-loop plan approval
- [x] Auto-approve mode for recordings
- [x] Error recovery for SDK crashes
- [x] Pre-computed analysis (eliminates Code Interpreter instability)

### 🔲 Remaining for Full Demo
- [ ] Teams webhook setup (create in Teams UI → paste URL in `.env`)
- [ ] Test Teams card delivery end-to-end
- [ ] Demo recording (clean run with `--auto` flag)

### 🔮 Future / Out of Scope
- [ ] Real CRM API integration (replace mocks)
- [ ] Multi-account batch processing
- [ ] Time-triggered automation (Azure Functions / Logic Apps)
- [ ] Historical trend storage + comparison
- [ ] Feedback loop from CSM actions

## 🛠️ Technical Notes

### Why No Code Interpreter?
We initially used Azure's Code Interpreter for statistical analysis. It caused persistent crashes:
- Code Interpreter generates internal function call IDs (`fc_...`)
- The Magentic orchestrator re-sends these IDs in progress ledgers
- Azure API rejects duplicate IDs → crash → reset loop

**Solution:** Pre-compute analysis locally with pandas/numpy. Deterministic, instant, no API calls.

### SDK/Orchestrator Quirks
- The Magentic orchestrator creates "progress ledgers" after each agent completes
- These ledgers sometimes trigger 400 errors from the Azure API
- Built-in reset mechanism recovers, but consumes rounds
- `MAX_ROUND_COUNT=15` and `MAX_RESET_COUNT=3` provide enough headroom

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
```

---

See [SPEC.md](SPEC.md) for the full implementation specification and [FEASIBILITY.md](FEASIBILITY.md) for the feasibility analysis.
