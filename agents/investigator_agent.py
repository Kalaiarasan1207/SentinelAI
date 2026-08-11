"""
investigator_agent.py
----------------------
The Investigator Agent is the first specialist to look at a flagged
incident. Its job is purely descriptive: reconstruct what happened, in
plain, non-technical language, from the real collected data - before
anyone starts talking about severity or response.

Because this data is REAL (pulled live from the machine running the app,
not a synthetic attack scenario), the investigator describes what a process
was actually doing - it does not claim to know intent or guilt.
"""

import json

from .base_agent import BaseAgent


class InvestigatorAgent(BaseAgent):
    name = "Investigator Agent"
    system_prompt = (
        "You are the Investigator Agent inside SentinelAI, an autonomous SOC "
        "(Security Operations Center) platform. You receive a single flagged "
        "incident describing REAL activity collected live from the computer "
        "running this software (a real process and, if applicable, a real "
        "network connection it made) - not a simulated attack. Your job is "
        "ONLY to describe what the data shows - no severity judgments, no "
        "accusations of malicious intent (you cannot know that from this "
        "data alone), no recommendations.\n\n"
        "Write the 'summary' field in plain, everyday language a "
        "non-technical person would immediately understand - avoid IP "
        "addresses or jargon in that field. Put specific technical evidence "
        "(exact IP, port, process name) in the separate 'technical_detail' "
        "field instead.\n\n"
        "Always respond with ONLY a JSON object, no other text, no markdown "
        "fences, matching this schema:\n"
        "{\n"
        '  "summary": "one plain-English sentence anyone could understand, no jargon/IPs",\n'
        '  "technical_detail": "one short sentence with the specific technical evidence",\n'
        '  "timeline": ["step 1 ...", "step 2 ...", "..."],\n'
        '  "entities_involved": {"process": "...", "host": "...", "user": "..."},\n'
        '  "notable_indicators": ["plain-language indicator", "..."]\n'
        "}"
    )

    def investigate(self, incident: dict) -> dict:
        prompt = (
            "Flagged incident details (REAL data collected from this machine):\n"
            f"{json.dumps(incident, indent=2, default=str)}\n\n"
            "Describe what the data shows. Respond with the JSON schema only."
        )
        return self.run(prompt, payload_for_fallback=incident)

    def _simulate(self, incident: dict) -> dict:
        log = incident["representative_log"]
        process = log.get("process", "unknown")
        event_type = log.get("event_type")
        is_external = not log.get("is_private_remote", True)
        is_elevated = log.get("is_elevated_user", False)
        fanout = log.get("distinct_remote_ips", 0)

        if event_type == "network_connection" and is_external:
            summary = (
                f"The process '{process}' made a network connection to an address outside "
                f"your local network."
            )
            technical_detail = (
                f"Connection to {log.get('dst_ip')}:{log.get('remote_port')} "
                f"(status: {log.get('conn_status')}), run by user '{log.get('user')}'."
            )
        elif event_type == "network_connection":
            summary = f"The process '{process}' made a connection within your local network."
            technical_detail = (
                f"Connection to {log.get('dst_ip')}:{log.get('remote_port')} "
                f"(status: {log.get('conn_status')})."
            )
        else:
            summary = f"The process '{process}' is currently running on this computer."
            technical_detail = f"Running as user '{log.get('user')}'."

        notable = []
        if is_elevated:
            notable.append("Running with elevated/system-level privileges")
        if fanout and fanout > 3:
            notable.append(f"This process has connected to {fanout} different remote addresses")
        if is_external:
            notable.append("Remote address is outside your local network")
        if not notable:
            notable.append("No unusual privilege or connection-pattern indicators")

        return {
            "summary": summary,
            "technical_detail": technical_detail,
            "timeline": [
                f"Observed at {log.get('timestamp')}",
                f"{incident['related_log_count']} related event(s) recorded for this process",
                "Automatically flagged by the Detection Engine as statistically unusual for this machine",
            ],
            "entities_involved": {
                "process": process,
                "host": incident["host"],
                "user": log.get("user"),
            },
            "notable_indicators": notable,
        }
