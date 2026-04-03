# MFM Contest Orchestrator — Feasibility Report

**Generated:** 2026-03-26  
**Scope:** Full spec feasibility for Bicep-deployable implementation

---

## Executive Summary

The spec is **highly feasible**. Every major component has a documented, GA or preview-supported Azure path. There is **one soft blocker** (Prophet in Code Interpreter) with a clean workaround, and **one design choice** (CRM integration) that is best solved with a mock for contest but can be upgraded to live later.

**Overall Feasibility Score: 8.6 / 10**

---

## Component Feasibility Scorecard

```
COMPONENT                        SCORE   STATUS         NOTES
─────────────────────────────────────────────────────────────────────────
Magentic Orchestration           9/10    ✅ BUILD TODAY   agent_framework pkg, exact API match
Azure OpenAI (GPT-5.3-codex)     10/10   ✅ BUILD TODAY   AzureOpenAIResponsesClient confirmed
Code Interpreter (Forecasting)   7/10    ⚠️ PARTIAL       statsmodels ✅, Prophet ❓ (see below)
Custom Function Tools            9/10    ✅ BUILD TODAY   Python functions → agent tools
CRM / MSX Integration            6/10    🔶 MOCK FIRST   MSX MCP is interactive-only; mock for demo
Bing Grounding (Web Search)      9/10    ✅ BUILD TODAY   web_search tool in Responses API
Synthetic Data Generation        10/10   ✅ BUILD TODAY   CSV, trivial to generate
Azure Functions Timer Trigger    10/10   ✅ BUILD TODAY   Standard Bicep-deployable
Email (Azure Comms Services)     9/10    ✅ BUILD TODAY   Python SDK, needs domain setup
Teams Webhook (Adaptive Card)    9/10    ✅ BUILD TODAY   POST JSON to webhook URL
Human-in-the-Loop Plan Review    10/10   ✅ BUILD TODAY   Native MagenticBuilder support
Fabric Lakehouse (optional)      6/10    🔶 STRETCH       Adds complexity, not needed for MVP
Dashboard (optional)             3/10    ❌ OUT OF SCOPE  Would need a full web app
```

---

## Deep Dive: What Can Be Built Today

### ✅ Magentic Orchestration (Core Architecture)

The spec's code skeleton is nearly **copy-paste from the official docs**. Confirmed working:

- `MagenticBuilder` with `participants`, `intermediate_outputs`, `manager_agent`
- `max_round_count`, `max_stall_count`, `max_reset_count` config
- Streaming events via `workflow.run(task, stream=True)`
- Human-in-the-loop plan review via `enable_plan_review=True`
- `MagenticPlanReviewRequest` / `MagenticPlanReviewResponse` API

```
Spec Code                         Docs Confirmation
──────────────────────────────────────────────────────
from agent_framework import Agent  ✅ Exact match
AzureOpenAIResponsesClient(...)   ✅ Exact match
MagenticBuilder(participants=...) ✅ Exact match
workflow.run(task, stream=True)   ✅ Exact match
```

**⚠️ One caveat from docs:** "It is untested how well the Magentic orchestration
will perform outside of the original Magentic-One design." Your churn-risk use
case is novel — expect some tuning of manager instructions and round limits.

### ✅ Azure OpenAI (GPT-5.3-codex)

Fully confirmed. `AzureOpenAIResponsesClient` supports:
- API key, Entra ID, and `AzureCliCredential` auth
- Code Interpreter tools via `client.get_code_interpreter_tool()`
- Custom function tools via Python functions
- Web search (Bing Grounding) via Responses API `web_search` tool

### ✅ Forecast Analyst Agent (with Code Interpreter)

Code Interpreter is confirmed available via `client.get_code_interpreter_tool()`.
It runs in a sandboxed Python environment with access to:

- ✅ pandas (confirmed)
- ✅ statsmodels (confirmed — ARIMA, exponential smoothing, Holt-Winters)
- ✅ numpy, scipy, matplotlib (standard sandbox packages)
- ❓ Prophet — **RISK** (see Blockers section)

**Recommendation:** Design the Forecast Analyst to use **statsmodels exponential
smoothing / ARIMA** as primary, with Prophet as an optional upgrade. This is
actually a stronger contest story — simpler models are more explainable.

### ✅ Context Research Agent (Bing Grounding)

`web_search` is the recommended tool in the Responses API. Requirements:
1. Provision a "Grounding with Bing Search" resource in Azure portal
2. Connect it to your AI project
3. Agent can then search for company news, industry trends, market signals

This maps directly to the spec's Context Research Agent capabilities.

### ✅ Report Generator Agent

Pure LLM reasoning — no tool dependencies. This is the simplest agent
to implement. Just needs well-crafted instructions for synthesis, risk
scoring, and recommendation generation.

### ✅ Delivery: Teams Adaptive Card

Incoming Webhooks accept Adaptive Card JSON via HTTP POST:
```
POST https://your-teams-webhook-url
Content-Type: application/json

{
  "type": "message",
  "attachments": [{
    "contentType": "application/vnd.microsoft.card.adaptive",
    "content": { /* Adaptive Card JSON */ }
  }]
}
```

No SDK needed — just `requests.post()`. High visual impact for demo.

### ✅ Delivery: Email (Azure Communication Services)

Full Python SDK available:
```
pip install azure-communication-email
```
Requires: Azure Communication Services resource + verified email domain.
Bicep-deployable.

### ✅ Azure Functions Timer Trigger

Standard pattern, fully Bicep-deployable:
```
schedule: "0 0 9 * * 1"  # Every Monday at 9 AM
```
For demo: can also run manually via CLI or HTTP trigger.

---

## Deep Dive: What Needs Mocking

### 🔶 CRM / MSX Integration

**Why mock:** The MSX MCP tools (visible in Copilot CLI) are designed for
*interactive terminal use* — they query Dataverse via Azure CLI auth and
return formatted text. They're NOT designed to be called programmatically
from inside an agent's function tool.

**What to mock:**
```python
def get_account_context(account_id: str) -> dict:
    """Mock CRM data for contest demo."""
    return {
        "account_name": "Contoso Ltd",
        "contract_renewal": "2026-06-30",
        "last_csm_meeting": "2026-02-10",
        "health_score": 45,
        "open_support_tickets": 3,
        "recent_escalations": 1,
        "csm_notes": "Customer expressed concerns about pricing in Feb review"
    }
```

**Path to production:** Replace mock with Dynamics 365 / Dataverse REST API
wrappers using `DefaultAzureCredential`. This is a well-documented pattern
but needs org-specific schema mapping.

**For contest impact:** Mock is *fine*. Judges will evaluate the orchestration
pattern and output quality, not whether you have a live CRM connection. Frame
it as "pluggable data source" in demo narrative.

### 🔶 Transaction Volume Data

Synthetic CSV generation is trivial and actually *preferred* for demo:
- Control the narrative (which accounts decline, by how much)
- Ensure reproducible results
- No dependency on external data

Generate 5-10 accounts × 26 weeks of data with intentional decline patterns.

---

## Blockers & Risks

### ⚠️ SOFT BLOCKER: Prophet in Code Interpreter

**Risk:** Facebook Prophet requires PyStan/CmdStan compilation. The Azure
Code Interpreter sandbox has a curated package list. Prophet may not be
available.

**Impact:** Medium — affects Forecast Analyst agent's tooling choice

**Mitigation (recommended):**
1. Use `statsmodels.tsa.holtwinters.ExponentialSmoothing` — confirmed available
2. Use `statsmodels.tsa.arima.model.ARIMA` — confirmed available
3. These are actually *better for the contest story*:
   - Simpler = more explainable
   - Faster execution in Code Interpreter
   - Lower risk of sandbox failures
4. If Prophet is needed: pre-compute forecasts locally and upload results as CSV

**Action:** Test Code Interpreter with `import prophet` early in development.
If it fails, switch to statsmodels (zero impact on architecture).

### ⚠️ RISK: Magentic Manager Instruction Tuning

The Magentic manager uses planning prompts from the original Magentic-One paper.
Your churn-risk domain is different from the research/coding tasks it was
designed for. Expect:
- 2-3 iterations of manager instruction tuning
- Possible need for custom `MagenticManagerBase` subclass
- Testing different `max_round_count` / `max_stall_count` values

**Mitigation:** Start with defaults, observe orchestration behavior, tune
iteratively. The docs confirm you can pass custom prompts via `MagenticBuilder`.

### ⚠️ RISK: Bing Grounding Resource Provisioning

Requires:
1. `Microsoft.Bing` resource provider registered in subscription
2. Grounding with Bing Search resource created (same resource group)
3. Connection configured in AI project

**Mitigation:** Straightforward Azure portal setup. With your Azure MCP tenant,
this should take ~10 minutes. Can be Bicep-deployed.

### ⚠️ RISK: Code Interpreter File Upload

The Forecast Analyst needs transaction data uploaded to Code Interpreter.
The mechanism for this via `AzureOpenAIResponsesClient` needs verification —
the Responses API supports file attachments but the exact `agent_framework`
wrapper pattern should be tested early.

**Mitigation:** If direct upload is tricky, embed data as inline JSON/CSV
in the agent's task prompt (works well for <100 rows of data).

---

## Recommended Build Sequence

```
Phase 1: Foundation                    ← Can start immediately
├── Synthetic data generation (CSV)
├── Azure OpenAI deployment (GPT-5.3-codex)
├── agent_framework package setup
└── Basic agent definitions (5 agents)

Phase 2: Core Agents                   ← Depends on Phase 1
├── Forecast Analyst + Code Interpreter test
├── Report Generator (pure LLM)
├── CRM Agent with mock data
└── Verify Code Interpreter packages

Phase 3: Orchestration                 ← Depends on Phase 2
├── MagenticBuilder wiring
├── Manager instruction tuning
├── Human-in-the-loop plan review
└── End-to-end flow testing

Phase 4: External Integration          ← Depends on Phase 1
├── Bing Grounding resource setup
├── Context Research Agent + web search
└── Integration testing

Phase 5: Delivery                      ← Depends on Phase 3
├── Teams Adaptive Card template
├── Email via Azure Comms Services
├── Output formatting & polish
└── Demo narrative preparation

Phase 6: Infrastructure-as-Code        ← Can start in parallel
├── Bicep templates (all resources)
├── Azure Functions timer trigger
├── Environment configuration
└── Deployment documentation
```

---

## Bicep Deployment Surface (for IaC planning)

Resources you'll need Bicep templates for:

```
Resource                                Bicep Type
────────────────────────────────────────────────────────────────
Azure OpenAI Service                    Microsoft.CognitiveServices/accounts
  └─ GPT-5.3-codex Deployment           .../accounts/deployments
Azure AI Foundry Project                Microsoft.MachineLearningServices/workspaces
Grounding with Bing Search              Microsoft.Bing/accounts
Azure Communication Services            Microsoft.Communication/communicationServices
  └─ Email Domain                       .../emailServices/domains
Azure Function App                      Microsoft.Web/sites
  └─ App Service Plan                   Microsoft.Web/serverfarms
  └─ Storage Account                    Microsoft.Storage/storageAccounts
Resource Group                          Microsoft.Resources/resourceGroups
Key Vault (secrets)                     Microsoft.KeyVault/vaults
```

---

## Summary Verdict

```
┌─────────────────────────────────────────────────────────────┐
│                  FEASIBILITY VERDICT                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Overall Score:           8.6 / 10                          │
│  Hard Blockers:           0                                 │
│  Soft Blockers:           1 (Prophet — clean workaround)    │
│  Mock Required:           1 (CRM data — by design)          │
│  Build-Today Components:  9 of 11                           │
│                                                             │
│  RECOMMENDATION: Proceed with implementation.               │
│  The spec is well-aligned with current Azure capabilities.  │
│  Start with synthetic data + statsmodels, mock CRM,         │
│  and build the Magentic orchestration pipeline end-to-end.  │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```
