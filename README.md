# MFM Contest Orchestrator

Proactive churn detection via **Magentic multi-agent orchestration**. A time-triggered system that monitors weekly transaction volumes, coordinates AI agents to investigate flagged accounts, and delivers actionable churn risk reports to Customer Success Managers.

## Quick Start

```bash
# 1. Clone and install
pip install -e ".[dev]"

# 2. Configure environment
cp .env.example .env
# Edit .env with your Azure Foundry endpoint and Teams webhook URL

# 3. Run an investigation
python -m src.main
```

## Architecture

```
Time Trigger → Magentic Manager (orchestrator)
                 ├── Forecast Analyst    (Code Interpreter — statsmodels)
                 ├── CRM Intelligence    (mock function tools)
                 ├── Context Researcher  (Bing web search)
                 └── Report Generator    (LLM synthesis)
               → Teams Adaptive Card delivery
```

## Project Structure

```
src/
├── main.py                  # Entry point
├── config.py                # Settings from .env
├── agents/                  # Agent definitions + prompts
├── tools/                   # CRM mocks, data loader
├── workflows/               # Magentic orchestration wiring
└── delivery/                # Teams Adaptive Card
data/                        # Synthetic transaction data
tests/                       # Validation tests
```

See [SPEC.md](SPEC.md) for full implementation spec.
