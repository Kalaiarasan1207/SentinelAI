"""
dashboard.py
-------------
Renders the SentinelAI SOC (Security Operations Center) dashboard to the
terminal using `rich`. Summarizes the whole pipeline run: how many logs
were processed, what was flagged, what each agent concluded, whether a
human approved the response, and what the Digital Twin projected.
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box

console = Console()

_SEVERITY_COLOR = {
    "critical": "bold white on red",
    "high": "bold red",
    "medium": "bold yellow",
    "low": "green",
}


def render_run_header(num_logs: int, num_incidents: int):
    console.rule("[bold cyan]SentinelAI — SOC Dashboard[/bold cyan]")
    console.print(
        f"Logs processed: [bold]{num_logs}[/bold]    "
        f"Incidents flagged by ML anomaly detector: [bold]{num_incidents}[/bold]\n"
    )


def render_incident(incident: dict, investigator: dict, threat: dict, risk: dict):
    severity = risk.get("severity", "low")
    style = _SEVERITY_COLOR.get(severity, "white")

    header = (
        f"Incident {incident['incident_id']}  |  process={incident['representative_log'].get('process','-')} "
        f"({incident['host_criticality']})  |  remote={incident['src_ip']}"
    )

    table = Table(show_header=False, box=box.SIMPLE, pad_edge=False)
    table.add_row("[bold]Investigator[/bold]", investigator.get("summary", "-"))
    table.add_row(
        "[bold]Threat Agent[/bold]",
        f"{threat.get('threat_category','-')}  confidence={threat.get('confidence','-')}",
    )
    table.add_row(
        "[bold]Risk Agent[/bold]",
        f"score={risk.get('risk_score','-')}/100  severity={severity}  {risk.get('urgency','')}",
    )
    src_tag = {
        "llm": "[dim](live Claude)[/dim]",
    }
    sources = {a["_source"] for a in (investigator, threat, risk) if "_source" in a}
    source_note = " / ".join(sorted(sources))

    table.add_row("[dim]Agent source[/dim]", f"[dim]{source_note}[/dim]")

    console.print(Panel(table, title=header, border_style=style.split()[-1] if " " in style else style))


def render_response(response: dict, approved: bool, twin_result: dict | None):
    table = Table(show_header=False, box=box.SIMPLE, pad_edge=False)
    table.add_row("[bold]Proposed actions[/bold]", ", ".join(response.get("recommended_actions", [])))
    table.add_row("[bold]Justification[/bold]", response.get("justification", "-"))
    table.add_row("[bold]Rollback plan[/bold]", response.get("rollback_plan", "-"))
    table.add_row("[bold]Human approval[/bold]", "✅ APPROVED" if approved else "❌ REJECTED")

    if approved and twin_result:
        table.add_row("", "")
        table.add_row("[bold cyan]Digital Twin projection[/bold cyan]", "")
        table.add_row(
            "Risk before → after",
            f"{twin_result['starting_risk_score']} → {twin_result['residual_risk_score']}",
        )
        table.add_row("Containment effectiveness", f"{twin_result['containment_effectiveness_pct']}%")
        table.add_row(
            "Estimated impact",
            f"{twin_result['estimated_downtime_minutes']} min disruption, "
            f"~{twin_result['estimated_affected_users']} other process(es) possibly affected",
        )
        table.add_row("Recommendation", twin_result["recommendation"])

    console.print(Panel(table, title="Response Agent → Human Approval → Digital Twin", border_style="cyan"))
    console.print()


def render_summary(processed_incidents: list[dict]):
    table = Table(title="Run Summary", box=box.SIMPLE_HEAVY)
    table.add_column("Incident")
    table.add_column("Host")
    table.add_column("Threat")
    table.add_column("Severity")
    table.add_column("Approved")
    table.add_column("Residual Risk")

    for item in processed_incidents:
        severity = item["risk"].get("severity", "low")
        style = _SEVERITY_COLOR.get(severity, "white")
        table.add_row(
            item["incident"]["incident_id"],
            item["incident"]["host"],
            item["threat"].get("threat_category", "-"),
            f"[{style}]{severity}[/{style}]",
            "✅" if item["approved"] else "❌",
            str(item["twin_result"]["residual_risk_score"]) if item.get("twin_result") else "-",
        )
    console.print(table)
