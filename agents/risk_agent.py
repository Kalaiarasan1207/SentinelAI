"""
risk_agent.py
--------------
The Risk Agent converts the Threat Agent's evidence-based classification
into a 0-100 risk score, so the analyst has a quick way to prioritize which
of the (real) flagged items are worth a closer look first.
"""

import json

from .base_agent import BaseAgent

_CATEGORY_BASE = {
    "High Connection Fan-Out": 60,
    "Elevated-Privilege Activity": 55,
    "External Connection": 35,
    "Benign Anomaly": 15,
}


class RiskAgent(BaseAgent):
    name = "Risk Agent"
    system_prompt = (
        "You are the Risk Agent inside SentinelAI. You receive the Threat "
        "Agent's evidence-based classification of REAL activity on a real "
        "computer, and you produce a 0-100 risk score plus a severity "
        "label. This is a real machine, not a simulated enterprise network - "
        "keep scores proportionate and avoid alarmist language for things "
        "that are very likely legitimate (e.g. a browser or update service "
        "making external connections). Do not recommend a response action - "
        "that is a different agent's job.\n\n"
        "Always respond with ONLY a JSON object, no other text, no markdown "
        "fences, matching this schema:\n"
        "{\n"
        '  "risk_score": 0,\n'
        '  "severity": "low | medium | high | critical",\n'
        '  "business_impact": "one to two calm, proportionate sentences",\n'
        '  "urgency": "one sentence on how quickly this is worth a look"\n'
        "}"
    )

    def assess(self, incident: dict, threat_report: dict) -> dict:
        prompt = (
            "Incident metadata (REAL data):\n"
            f"{json.dumps(incident, indent=2, default=str)}\n\n"
            "Threat Agent's classification:\n"
            f"{json.dumps(threat_report, indent=2, default=str)}\n\n"
            "Assess risk. Respond with the JSON schema only."
        )
        return self.run(prompt, payload_for_fallback={"incident": incident, "threat_report": threat_report})

    def _simulate(self, payload: dict) -> dict:
        incident = payload["incident"]
        threat_report = payload["threat_report"]
        category = threat_report.get("threat_category", "Benign Anomaly")
        confidence = threat_report.get("confidence", 0.5)

        base = _CATEGORY_BASE.get(category, 15)
        risk_score = min(100, round(base * (0.6 + confidence)))

        if risk_score >= 75:
            severity, urgency = "critical", "Worth checking right away."
        elif risk_score >= 50:
            severity, urgency = "high", "Worth a look within the next hour."
        elif risk_score >= 25:
            severity, urgency = "medium", "Worth reviewing when convenient."
        else:
            severity, urgency = "low", "No urgency - routine background activity."

        return {
            "risk_score": risk_score,
            "severity": severity,
            "business_impact": (
                f"If this turned out to be unwanted software or unauthorized access, "
                f"a '{category.lower()}' finding could mean data leaving your computer "
                f"or something running with more access than it should have. Most findings "
                f"like this turn out to be legitimate software behaving normally."
            ),
            "urgency": urgency,
        }
