"""Entry point for the churn risk investigation system."""

import asyncio
import json
import logging
import sys

# Suppress noisy SDK warnings (e.g. progress ledger resets) during demos
logging.getLogger("agent_framework_orchestrations").setLevel(logging.ERROR)
logging.getLogger("agent_framework").setLevel(logging.ERROR)
logging.getLogger("azure").setLevel(logging.ERROR)

from azure.identity.aio import AzureCliCredential
from agent_framework.foundry import FoundryChatClient

from src import config
from src.tools.data_loader import load_transaction_csv, load_account_metadata
from src.workflows.churn_investigation import run_investigation
from src.delivery.teams_card import build_adaptive_card, parse_report_json, send_to_teams
from src.console import (
    console,
    print_header,
    print_data_loaded,
    print_auto_mode,
    print_report_summary,
    print_delivery_status,
    print_error,
    print_warning,
    start_timer,
)


async def main(auto_approve: bool = False) -> None:
    """Run the churn risk investigation pipeline."""
    start_timer()

    # --- Validate config ---
    if not config.FOUNDRY_PROJECT_ENDPOINT:
        print_error("FOUNDRY_PROJECT_ENDPOINT not set. Copy .env.example → .env and configure.")
        sys.exit(1)

    # --- Load data ---
    account_id = "ACCT-001"
    transaction_data = load_transaction_csv(account_id)
    account_meta = load_account_metadata(account_id)
    account_name = account_meta["account_name"] if account_meta else account_id

    print_data_loaded(account_name, account_id, config.LOOKBACK_WEEKS)

    if auto_approve:
        print_auto_mode()

    # --- Initialize client ---
    credential = AzureCliCredential()

    client = FoundryChatClient(
        project_endpoint=config.FOUNDRY_PROJECT_ENDPOINT,
        model=config.FOUNDRY_MODEL,
        credential=credential,
    )

    # --- Run investigation ---
    try:
        final_report_text = await run_investigation(
            client=client,
            account_id=account_id,
            transaction_data=transaction_data,
            account_name=account_name,
            auto_approve_plan=auto_approve,
        )
    finally:
        await credential.close()

    # --- Display final report ---
    report_dict = parse_report_json(final_report_text)
    if report_dict:
        print_report_summary(report_dict)
    else:
        print_warning("Could not parse structured JSON from report.")
        console.print(final_report_text)

    # --- Teams delivery ---
    card_saved = False
    card_path = ""
    teams_sent = False
    report_path = ""

    if report_dict:
        card = build_adaptive_card(report_dict)

        # Save card JSON
        card_output = config.PROJECT_ROOT / "output"
        card_output.mkdir(exist_ok=True)
        card_file = card_output / f"card_{account_id}.json"
        with open(card_file, "w") as f:
            json.dump(card, f, indent=2)
        card_saved = True
        card_path = str(card_file)

        # Send to Teams (suppress internal prints — we handle status ourselves)
        teams_sent = await send_to_teams(card, config.TEAMS_WEBHOOK_URL)

    # Save full report
    output_dir = config.PROJECT_ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    report_file = output_dir / f"report_{account_id}.txt"
    with open(report_file, "w") as f:
        f.write(final_report_text)
    report_path = str(report_file)

    print_delivery_status(card_saved, card_path, teams_sent, report_path)


def cli():
    """CLI entry point."""
    auto = "--auto" in sys.argv
    print_header()
    asyncio.run(main(auto_approve=auto))


if __name__ == "__main__":
    cli()
