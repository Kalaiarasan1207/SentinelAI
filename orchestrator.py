"""
orchestrator.py
-----------------
Wires the full SentinelAI pipeline together, matching the architecture:

    Real Activity Collection (this computer)
          |
    ML Anomaly Detection
          |
    Multi-Agent System (Investigator -> Threat -> Risk)
          |
    Response Agent
          |
    Human Approval
          |
    Digital Twin (simulation only)
          |
    SOC Dashboard
"""

from real_log_collector import collect_real_logs
from anomaly_detector import detect_anomalies
from agents import InvestigatorAgent, ThreatAgent, RiskAgent, ResponseAgent
from digital_twin import DigitalTwin
import dashboard


def run_pipeline(
    max_logs: int = 300,
    max_incidents_to_investigate: int = 4,
    auto_approve: bool = False,
    seed: int = None,
):
    investigator = InvestigatorAgent()
    threat_agent = ThreatAgent()
    risk_agent = RiskAgent()
    response_agent = ResponseAgent()
    twin = DigitalTwin(seed=seed)

    if not investigator.is_live:
        dashboard.console.print(
            "[yellow]No ANTHROPIC_API_KEY found in environment — agents will run in "
            "[bold]simulated[/bold] mode. Set ANTHROPIC_API_KEY to use live Claude "
            "reasoning.[/yellow]\n"
        )

    # 1. Real Activity Collection - real processes/connections from this machine
    logs = collect_real_logs(max_total=max_logs)

    # 2. ML Anomaly Detection
    incidents, _df = detect_anomalies(logs, top_n=30)
    incidents = incidents[:max_incidents_to_investigate]

    dashboard.render_run_header(num_logs=len(logs), num_incidents=len(incidents))

    processed = []
    for incident in incidents:
        # 3. Multi-Agent System
        investigator_report = investigator.investigate(incident)
        threat_report = threat_agent.classify(incident, investigator_report)
        risk_report = risk_agent.assess(incident, threat_report)

        dashboard.render_incident(incident, investigator_report, threat_report, risk_report)

        # 4. Response Agent
        response = response_agent.propose(incident, investigator_report, threat_report, risk_report)

        # 5. Human Approval (simulated CLI gate)
        approved = _get_human_approval(incident, response, risk_report, auto_approve)

        # 6. Digital Twin (only runs if approved - simulation only, never real)
        twin_result = None
        if approved:
            twin_result = twin.simulate(incident, risk_report, response.get("recommended_actions", []))

        dashboard.render_response(response, approved, twin_result)

        processed.append({
            "incident": incident,
            "investigator": investigator_report,
            "threat": threat_report,
            "risk": risk_report,
            "response": response,
            "approved": approved,
            "twin_result": twin_result,
        })

    # 7. SOC Dashboard summary
    dashboard.render_summary(processed)
    return processed


def _get_human_approval(incident, response, risk_report, auto_approve: bool) -> bool:
    if auto_approve:
        return True

    dashboard.console.print(
        f"\n[bold]Human approval required[/bold] for incident {incident['incident_id']} "
        f"(severity={risk_report.get('severity')}):"
    )
    dashboard.console.print(f"  Proposed actions: {response.get('recommended_actions')}")
    try:
        answer = input("  Approve response? [y/N]: ").strip().lower()
    except EOFError:
        answer = "n"
    return answer == "y"


if __name__ == "__main__":
    run_pipeline()
