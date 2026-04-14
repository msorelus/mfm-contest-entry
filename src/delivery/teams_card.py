"""Teams Adaptive Card builder and webhook delivery."""

import json
import logging
import re
from pathlib import Path

import httpx
from pydantic import ValidationError

from src.delivery.models import ChurnRiskReport

logger = logging.getLogger(__name__)


TEMPLATE_PATH = Path(__file__).parent / "card_template.json"

RISK_STYLES = {
    "Critical": "attention",
    "High": "warning",
    "Medium": "accent",
    "Low": "good",
}

RISK_COLORS = {
    "Critical": "Attention",
    "High": "Warning",
    "Medium": "Accent",
    "Low": "Good",
}

RISK_ICONS = {
    "Critical": "🔴",
    "High": "🟠",
    "Medium": "🟡",
    "Low": "🟢",
}

RISK_DESCRIPTIONS = {
    "Critical": "Immediate intervention required",
    "High": "Urgent attention needed",
    "Medium": "Monitor closely — proactive outreach recommended",
    "Low": "Routine follow-up sufficient",
}


def _load_template() -> str:
    """Load the Adaptive Card JSON template as a raw string.

    Returned as a string (not parsed) so that non-string placeholders
    like boolean ``${signal_2_visible}`` survive until substitution.
    """
    with open(TEMPLATE_PATH) as f:
        return f.read()


def build_adaptive_card(report: dict) -> dict:
    """Build a Teams Adaptive Card from a churn risk report dict.

    Validates the report against :class:`ChurnRiskReport` before
    performing string template substitution on the card template.
    Raises ``pydantic.ValidationError`` if the report is malformed.
    """
    validated = ChurnRiskReport.model_validate(report)
    # Use the validated (and default-filled) data for the rest of the build
    report = validated.model_dump()

    template_str = _load_template()

    forecast = report.get("forecast_deviation", {})
    crm = report.get("crm_context", {})
    recommendations = report.get("recommendations", [])
    external = report.get("external_context", [])
    risk_level = str(report.get("risk_level", "Medium"))

    # Round deviation to 1 decimal for cleaner display
    raw_dev = forecast.get("deviation_pct", "N/A")
    deviation_display = str(round(float(raw_dev), 1)) if isinstance(raw_dev, (int, float)) else str(raw_dev)

    # Confidence: handle both 0-1 and 0-100 ranges
    raw_conf = forecast.get("confidence", 0)
    if isinstance(raw_conf, (int, float)):
        conf_pct = round(raw_conf * 100) if raw_conf <= 1 else round(raw_conf)
        confidence_display = str(conf_pct) if conf_pct > 0 else "N/A"
    else:
        confidence_display = str(raw_conf) if raw_conf else "N/A"

    # Split external signals into individual quote blocks (up to 3)
    signals = external if external else ["No significant external signals detected"]

    replacements = {
        "${account_name}": str(report.get("account_name", "Unknown")),
        "${account_id}": str(report.get("account_id", "")),
        "${risk_level}": risk_level,
        "${risk_score}": str(report.get("risk_score", "N/A")),
        "${risk_style}": RISK_STYLES.get(risk_level, "emphasis"),
        "${risk_color}": RISK_COLORS.get(risk_level, "Default"),
        "${risk_icon}": RISK_ICONS.get(risk_level, "⚪"),
        "${risk_description}": RISK_DESCRIPTIONS.get(risk_level, "Review recommended"),
        "${deviation_pct}": deviation_display,
        "${weeks_declining}": str(forecast.get("weeks_declining", "N/A")),
        "${confidence}": confidence_display,
        "${contract_renewal}": str(crm.get("contract_renewal", "N/A")),
        "${days_to_renewal}": str(crm.get("days_to_renewal", "N/A")),
        "${health_score}": str(crm.get("health_score", "N/A")),
        "${nps_score}": str(crm.get("nps_score", "N/A")),
        "${nps_trend}": str(crm.get("nps_trend", "—")),
        "${open_tickets}": str(crm.get("open_support_tickets", "N/A")),
        "${critical_tickets}": str(crm.get("critical_tickets", "N/A")),
        "${signal_1}": signals[0] if len(signals) > 0 else "",
        "${signal_2}": signals[1] if len(signals) > 1 else "",
        "${signal_3}": signals[2] if len(signals) > 2 else "",
        "${signal_2_visible}": "true" if len(signals) > 1 else "false",
        "${signal_3_visible}": "true" if len(signals) > 2 else "false",
        "${rationale}": str(report.get("rationale", "")),
        "${recommendation_1}": recommendations[0] if len(recommendations) > 0 else "",
        "${recommendation_2}": recommendations[1] if len(recommendations) > 1 else "",
        "${recommendation_3}": recommendations[2] if len(recommendations) > 2 else "",
    }

    for placeholder, value in replacements.items():
        # JSON-escape the value so newlines, quotes, backslashes, etc.
        # don't break the template JSON structure.
        safe_value = json.dumps(value)[1:-1]  # strip surrounding quotes
        template_str = template_str.replace(placeholder, safe_value)

    return json.loads(template_str)


def parse_report_json(report_text: str) -> dict | None:
    """Attempt to extract a JSON object from the report text.

    The ReportGenerator may wrap its JSON in markdown code fences.
    """
    # Try to find JSON block in markdown fences
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", report_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Try parsing the whole text as JSON
    try:
        return json.loads(report_text)
    except json.JSONDecodeError:
        pass

    # Last resort: find the first { ... } that looks like a complete JSON object
    brace_start = report_text.find("{")
    if brace_start != -1:
        depth = 0
        for i in range(brace_start, len(report_text)):
            if report_text[i] == "{":
                depth += 1
            elif report_text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(report_text[brace_start : i + 1])
                    except json.JSONDecodeError:
                        break

    return None


async def send_to_teams(card: dict, webhook_url: str) -> bool:
    """POST an Adaptive Card to a Teams Workflow webhook.

    Returns True on success (200 or 202), False on failure.
    """
    if not webhook_url or webhook_url.startswith("https://your-org"):
        logger.info("Teams webhook not configured — skipping delivery.")
        return False

    payload = {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": card,
            }
        ],
    }

    async with httpx.AsyncClient() as http:
        try:
            resp = await http.post(
                webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30.0,
            )
            if resp.status_code in (200, 202):
                logger.info("Adaptive Card delivered to Teams successfully.")
                return True
            else:
                logger.warning("Teams webhook returned %s: %s", resp.status_code, resp.text)
                return False
        except httpx.HTTPError as e:
            logger.warning("Teams delivery failed: %s", e)
            return False
