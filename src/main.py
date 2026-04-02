"""Entry point for the churn risk investigation system."""

import asyncio
import json
import sys

from azure.identity.aio import AzureCliCredential
from agent_framework.foundry import FoundryChatClient

from src import config
from src.tools.data_loader import load_transaction_csv, load_account_metadata
from src.workflows.churn_investigation import run_investigation
from src.delivery.teams_card import build_adaptive_card, parse_report_json, send_to_teams


async def main(auto_approve: bool = False) -> None:
    """Run the churn risk investigation pipeline."""
    # --- Validate config ---
    if not config.FOUNDRY_PROJECT_ENDPOINT:
        print("❌ FOUNDRY_PROJECT_ENDPOINT not set. Copy .env.example → .env and configure.")
        sys.exit(1)

    # --- Load data ---
    print("📊 Loading transaction data...")
    account_id = "ACCT-001"
    transaction_data = load_transaction_csv(account_id)
    account_meta = load_account_metadata(account_id)
    account_name = account_meta["account_name"] if account_meta else account_id

    print(f"   Account: {account_name} ({account_id})")
    print(f"   Data: {config.LOOKBACK_WEEKS} weeks of transaction volumes\n")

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
    print("\n" + "=" * 60)
    print("📄 FINAL CHURN RISK REPORT")
    print("=" * 60)
    print(final_report_text)

    # --- Teams delivery ---
    report_dict = parse_report_json(final_report_text)
    if report_dict:
        print("\n" + "-" * 60)
        print("📨 Preparing Teams Adaptive Card...")
        card = build_adaptive_card(report_dict)

        # Save card JSON for inspection
        card_output = config.PROJECT_ROOT / "output"
        card_output.mkdir(exist_ok=True)
        card_file = card_output / f"card_{account_id}.json"
        with open(card_file, "w") as f:
            json.dump(card, f, indent=2)
        print(f"   Card JSON saved to: {card_file}")

        # Send to Teams
        await send_to_teams(card, config.TEAMS_WEBHOOK_URL)
    else:
        print("\n⚠️  Could not parse structured JSON from report.")
        print("   Report delivered as plain text above.")

    # Save full report
    output_dir = config.PROJECT_ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    report_file = output_dir / f"report_{account_id}.txt"
    with open(report_file, "w") as f:
        f.write(final_report_text)
    print(f"\n💾 Full report saved to: {report_file}")


def cli():
    """CLI entry point."""
    auto = "--auto" in sys.argv
    if auto:
        print("🤖 Running in auto-approve mode (for recording)\n")
    asyncio.run(main(auto_approve=auto))


if __name__ == "__main__":
    cli()
