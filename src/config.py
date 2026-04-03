"""Application settings loaded from environment variables."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# --- Paths ---
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

# --- Azure Foundry ---
FOUNDRY_PROJECT_ENDPOINT: str = os.environ.get("FOUNDRY_PROJECT_ENDPOINT", "")
FOUNDRY_MODEL: str = os.environ.get("FOUNDRY_MODEL", "gpt-5.3-codex")

# --- Teams ---
TEAMS_WEBHOOK_URL: str = os.environ.get("TEAMS_WEBHOOK_URL", "")

# --- Investigation Thresholds ---
DEVIATION_THRESHOLD_PCT: float = float(os.environ.get("DEVIATION_THRESHOLD_PCT", "15.0"))
CONFIDENCE_THRESHOLD: float = float(os.environ.get("CONFIDENCE_THRESHOLD", "0.80"))
LOOKBACK_WEEKS: int = int(os.environ.get("LOOKBACK_WEEKS", "26"))

# --- Magentic Orchestration ---
MAX_ROUND_COUNT: int = int(os.environ.get("MAX_ROUND_COUNT", "15"))
MAX_STALL_COUNT: int = int(os.environ.get("MAX_STALL_COUNT", "3"))
MAX_RESET_COUNT: int = int(os.environ.get("MAX_RESET_COUNT", "3"))
