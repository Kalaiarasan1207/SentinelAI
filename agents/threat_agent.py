"""
threat_agent.py
----------------
The Threat Agent takes the Investigator's factual report about REAL
activity and classifies it using honest, evidence-based categories - not
named attacks (this is real activity on a real machine, most of which is
completely legitimate; the agent must not overclaim malicious intent it
cannot actually verify from this data alone).
"""

import json

from .base_agent import BaseAgent

_PLAIN_EXPLANATIONS = {
    "External Connection": "This process talked to an address outside your local network. Most software does this normally (updates, cloud sync, browsing) - it's worth a quick look, not necessarily a problem.",
    "High Connection Fan-Out": "This process connected to an unusually large number of different remote addresses, which stands out statistically even if there's an innocent explanation.",
    "Elevated-Privilege Activity": "This process is running with system/admin-level privileges, which deserves extra scrutiny since it has more access than a normal process.",
    "Benign Anomaly": "This looked statistically different from the rest of your machine's activity, but doesn't match any specific concerning pattern.",
}


class ThreatAgent(BaseAgent):
    name = "Threat Agent"
    system_prompt = (
        "You are the Threat Agent inside SentinelAI. You receive an "
        "Investigator Agent's factual report about REAL activity collected "
        "live from a real computer (not a simulated attack). Classify it "
        "using an honest, evidence-based category - do not claim to have "
        "detected a specific named attack or malicious intent unless the "
        "evidence genuinely supports it; most real activity is legitimate. "
        "Prefer categories like 'External Connection', 'High Connection "
        "Fan-Out', 'Elevated-Privilege Activity', or 'Benign Anomaly'.\n\n"
        "Also write a one-sentence 'plain_explanation' of what that category "
        "means in everyday language, being careful not to alarm the reader "
        "about something that is very likely legitimate.\n\n"
        "Always respond with ONLY a JSON object, no other text, no markdown "
        "fences, matching this schema:\n"
        "{\n"
        '  "threat_category": "e.g. External Connection / High Connection Fan-Out / '
        'Elevated-Privilege Activity / Benign Anomaly",\n'
        '  "plain_explanation": "one plain-English sentence, calm and non-alarmist",\n'
        '  "confidence": 0.0,\n'
        '  "reasoning": "one to two sentences justifying the classification from the evidence"\n'
        "}"
    )

    def classify(self, incident: dict, investigator_report: dict) -> dict:
        prompt = (
            "Incident metadata (REAL data):\n"
            f"{json.dumps(incident, indent=2, default=str)}\n\n"
            "Investigator Agent's report:\n"
            f"{json.dumps(investigator_report, indent=2, default=str)}\n\n"
            "Classify this. Respond with the JSON schema only."
        )
        return self.run(prompt, payload_for_fallback=incident)

    def _simulate(self, incident: dict) -> dict:
        log = incident["representative_log"]
        is_external = not log.get("is_private_remote", True)
        is_elevated = log.get("is_elevated_user", False)
        fanout = log.get("distinct_remote_ips", 0)

        if fanout and fanout > 3:
            category = "High Connection Fan-Out"
            confidence = 0.75
        elif is_elevated and log.get("event_type") == "network_connection":
            category = "Elevated-Privilege Activity"
            confidence = 0.7
        elif is_external:
            category = "External Connection"
            confidence = 0.6
        else:
            category = "Benign Anomaly"
            confidence = 0.4

        reasoning = (
            f"Based on real observed signals for process '{log.get('process')}': "
            f"external={is_external}, elevated_privileges={is_elevated}, "
            f"distinct_remote_ips={fanout}, anomaly_score={incident['anomaly_score']}."
        )
        return {
            "threat_category": category,
            "plain_explanation": _PLAIN_EXPLANATIONS.get(category, ""),
            "confidence": confidence,
            "reasoning": reasoning,
        }
