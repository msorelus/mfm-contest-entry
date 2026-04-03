"""Rich console utilities for polished demo-friendly terminal output."""

import time

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich.style import Style
from rich.theme import Theme

THEME = Theme(
    {
        "header": "bold bright_cyan",
        "phase": "bold white",
        "agent": "bold magenta",
        "success": "bold green",
        "warning": "bold yellow",
        "error": "bold red",
        "muted": "dim white",
        "accent": "bold cyan",
        "critical": "bold red",
        "high": "bold yellow",
        "medium": "bold cyan",
        "low": "bold green",
    }
)

console = Console(theme=THEME, highlight=False)

RISK_STYLES = {
    "Critical": ("🔴", "critical", "red"),
    "High": ("🟠", "high", "yellow"),
    "Medium": ("🟡", "medium", "cyan"),
    "Low": ("🟢", "low", "green"),
}

AGENT_ICONS = {
    "ForecastAnalyst": "📉",
    "CRMIntelligence": "🏢",
    "ContextResearcher": "🌐",
    "ReportGenerator": "📋",
    "Manager": "🎯",
}

_start_time: float | None = None


def print_header() -> None:
    """Print the branded application header."""
    title = Text()
    title.append("🔍 MFM Churn Risk Orchestrator\n", style="bold bright_cyan")
    title.append("   Multi-Agent Investigation System", style="dim white")

    console.print(
        Panel(
            title,
            border_style="bright_cyan",
            padding=(1, 3),
        )
    )
    console.print()


def start_timer() -> None:
    """Start the elapsed time tracker."""
    global _start_time
    _start_time = time.time()


def print_phase(label: str, detail: str = "") -> None:
    """Print a major phase heading."""
    text = f"[phase]{label}[/phase]"
    if detail:
        text += f"  [muted]{detail}[/muted]"
    console.print(f"  {text}")


def print_step(label: str, indent: int = 4) -> None:
    """Print an indented step within a phase."""
    pad = " " * indent
    console.print(f"{pad}[muted]├─[/muted] {label}")


def print_step_last(label: str, indent: int = 4) -> None:
    """Print the last step in a group (└─ instead of ├─)."""
    pad = " " * indent
    console.print(f"{pad}[muted]└─[/muted] {label}")


def print_success(label: str, indent: int = 2) -> None:
    """Print a success message."""
    pad = " " * indent
    console.print(f"{pad}[success]✓[/success] {label}")


def print_warning(label: str, indent: int = 2) -> None:
    """Print a warning message."""
    pad = " " * indent
    console.print(f"{pad}[warning]⚠[/warning]  {label}")


def print_error(label: str, indent: int = 2) -> None:
    """Print an error message."""
    pad = " " * indent
    console.print(f"{pad}[error]✗[/error] {label}")


def print_data_loaded(account_name: str, account_id: str, weeks: int) -> None:
    """Print the data loading summary."""
    console.print()
    print_phase("📊 Loading Data")
    print_step(f"Account: [accent]{account_name}[/accent] ({account_id})")
    print_step(f"Transaction history: [accent]{weeks}[/accent] weeks")
    print_step_last("Pre-computing statistical analysis")
    console.print()


def print_auto_mode() -> None:
    """Print the auto-approve mode indicator."""
    console.print("  [muted]🤖 Auto-approve mode enabled[/muted]")
    console.print()


def print_investigation_start(account_name: str, account_id: str) -> None:
    """Print the investigation start banner."""
    text = Text()
    text.append(f"🔍 Investigating: {account_name}", style="bold white")
    text.append(f"  ({account_id})", style="dim white")

    console.print(
        Panel(
            text,
            border_style="bright_cyan",
            padding=(0, 2),
        )
    )
    console.print()


def print_plan(plan_text: str, auto_approve: bool) -> None:
    """Print the investigation plan in a styled panel."""
    subtitle = "[success]✅ Auto-approved[/success]" if auto_approve else None
    console.print(
        Panel(
            plan_text.strip(),
            title="[bold]📋 Investigation Plan[/bold]",
            subtitle=subtitle,
            border_style="cyan",
            padding=(1, 2),
        )
    )
    console.print()


def print_progress(progress_data: dict) -> None:
    """Print current progress in a compact format."""
    console.print(
        Panel(
            str(progress_data),
            title="📊 Current Progress",
            border_style="dim",
            padding=(0, 2),
        )
    )


def print_agent_start(agent_name: str) -> None:
    """Print an agent starting indicator."""
    icon = AGENT_ICONS.get(agent_name, "🤖")
    console.print(f"\n  {icon} [agent]{agent_name}[/agent]", end="")


def print_agent_streaming(text_chunk: str) -> None:
    """Print a streaming text chunk from an agent (raw, inline)."""
    console.file.write(text_chunk)
    console.file.flush()


def print_agent_done(agent_name: str, elapsed: float) -> None:
    """Print agent completion with timing."""
    icon = AGENT_ICONS.get(agent_name, "🤖")
    console.print(
        f"  {icon} [agent]{agent_name}[/agent] "
        f"[muted]{'·' * 20}[/muted] [success]✓[/success] "
        f"[muted]{elapsed:.0f}s[/muted]"
    )


def print_report_summary(report: dict) -> None:
    """Print a polished summary panel of the final report."""
    risk_level = report.get("risk_level", "Unknown")
    risk_icon, risk_style, border_color = RISK_STYLES.get(
        risk_level, ("⚪", "muted", "white")
    )

    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column("Key", style="bold white", min_width=14)
    table.add_column("Value")

    table.add_row(
        "Risk Level",
        f"{risk_icon}  [{risk_style}]{risk_level}[/{risk_style}] "
        f"({report.get('risk_score', 'N/A')}/100)",
    )

    forecast = report.get("forecast_deviation", {})
    table.add_row(
        "Volume",
        f"[{risk_style}]{forecast.get('deviation_pct', 'N/A')}%[/{risk_style}] deviation",
    )
    table.add_row("Declining", f"{forecast.get('weeks_declining', 'N/A')} consecutive weeks")

    crm = report.get("crm_context", {})
    table.add_row("Health Score", f"{crm.get('health_score', 'N/A')}/100")
    table.add_row("NPS", f"{crm.get('nps_score', 'N/A')} ({crm.get('nps_trend', '—')})")
    table.add_row("Renewal", f"{crm.get('days_to_renewal', 'N/A')} days")
    table.add_row(
        "Open Tickets",
        f"{crm.get('open_support_tickets', 'N/A')} "
        f"({crm.get('critical_tickets', 0)} critical)",
    )

    recs = report.get("recommendations", [])
    if recs:
        table.add_row("", "")  # spacer
        table.add_row("[bold]Actions[/bold]", "")
        for i, rec in enumerate(recs, 1):
            # Truncate long recommendations for the summary
            short = rec[:120] + "..." if len(rec) > 120 else rec
            table.add_row(f"  {i}.", short)

    console.print()
    console.print(
        Panel(
            table,
            title="[bold]📄 Investigation Complete[/bold]",
            border_style=border_color,
            padding=(1, 1),
        )
    )


def print_delivery_status(
    card_saved: bool,
    card_path: str,
    teams_sent: bool,
    report_path: str,
) -> None:
    """Print the delivery and save status footer."""
    console.print()
    print_phase("📨 Delivery")
    if card_saved:
        print_step(f"Card JSON → [muted]{card_path}[/muted]")
    if teams_sent:
        print_step("[success]✓[/success] Adaptive Card delivered to Teams")
    else:
        print_step("[warning]⚠[/warning]  Teams delivery skipped or failed")
    print_step_last(f"Report → [muted]{report_path}[/muted]")

    if _start_time:
        elapsed = time.time() - _start_time
        minutes = int(elapsed // 60)
        seconds = int(elapsed % 60)
        console.print(f"\n  [muted]⏱  Completed in {minutes}m {seconds}s[/muted]")
    console.print()


def print_error_recovery(agent_count: int, agent_names: list[str]) -> None:
    """Print error recovery status."""
    console.print()
    print_warning(
        f"Workflow interrupted — recovered output from "
        f"[accent]{agent_count}[/accent] agent(s): {', '.join(agent_names)}"
    )
