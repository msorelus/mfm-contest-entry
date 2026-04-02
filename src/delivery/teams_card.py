"""Teams Adaptive Card builder and webhook delivery."""

import json
import re
from pathlib import Path

import httpx


TEMPLATE_PATH = Path(__file__).parent / "card_template.json"


def _load_template() -> dict:
    """Load the Adaptive Card JSON template."""
    with open(TEMPLATE_PATH) as f:
        return json.load(f)


def build_adaptive_card(report: dict) -> dict:
    """Build a Teams Adaptive Card from a churn risk report dict.

    Performs string template substitution on the card template using
    report fields.
    """
    template_str = json.dumps(_load_template())

    forecast = report.get("forecast_deviation", {})
    crm = report.get("crm_context", {})
    recommendations = report.get("recommendations", [])

    replacements = {
        "${account_name}": str(report.get("account_name", "Unknown")),
        "${account_id}": str(report.get("account_id", "")),
        "${risk_level}": str(report.get("risk_level", "Unknown")),
        "${risk_score}": str(report.get("risk_score", "N/A")),
        "${deviation_pct}": str(forecast.get("deviation_pct", "N/A")),
        "${weeks_declining}": str(forecast.get("weeks_declining", "N/A")),
        "${confidence}": str(round(forecast.get("confidence", 0) * 100)),
        "${contract_renewal}": str(crm.get("contract_renewal", "N/A")),
        "${days_to_renewal}": str(crm.get("days_to_renewal", "N/A")),
        "${health_score}": str(crm.get("health_score", "N/A")),
        "${open_tickets}": str(crm.get("open_support_tickets", "N/A")),
        "${critical_tickets}": str(crm.get("critical_tickets", "N/A")),
        "${rationale}": str(report.get("rationale", "")),
        "${recommendation_1}": recommendations[0] if len(recommendations) > 0 else "",
        "${recommendation_2}": recommendations[1] if len(recommendations) > 1 else "",
        "${recommendation_3}": recommendations[2] if len(recommendations) > 2 else "",
    }

    for placeholder, value in replacements.items():
        template_str = template_str.replace(placeholder, value)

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
    """POST an Adaptive Card to a Teams Incoming Webhook.

    Returns True on success, False on failure.
    """
    if not webhook_url or webhook_url.startswith("https://your-org"):
        print("⚠️  Teams webhook not configured — skipping delivery.")
        print("   Set TEAMS_WEBHOOK_URL in .env to enable.")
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
            if resp.status_code == 200:
                print("✅ Adaptive Card delivered to Teams successfully!")
                return True
            else:
                print(f"❌ Teams webhook returned {resp.status_code}: {resp.text}")
                return False
        except httpx.HTTPError as e:
            print(f"❌ Teams delivery failed: {e}")
            return False
