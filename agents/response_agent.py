"""
response_agent.py
-------------------
The Response Agent proposes a plan appropriate for a single real endpoint
(the computer this is running on) - never a multi-server enterprise action.
It NEVER executes anything itself, and since this data is real, that
distinction matters more than ever: nothing here ever actually terminates
a real process or blocks a real address on your machine. Every action goes
through human approval and is then only *simulated* by the Digital Twin.
"""

import json

from .base_agent import BaseAgent

_ACTION_LIBRARY = {
    "High Connection Fan-Out": ["monitor_closely", "block_remote_address"],
    "Elevated-Privilege Activity": ["monitor_closely", "review_process"],
    "External Connection": ["monitor_closely"],
    "Benign Anomaly": ["monitor_only"],
}


class ResponseAgent(BaseAgent):
    name = "Response Agent"
    system_prompt = (
        "You are the Response Agent inside SentinelAI. You receive the "
        "combined findings about REAL activity on a real computer and "
        "propose a proportionate next step. You NEVER claim to have "
        "executed anything - you only propose actions for a human to "
        "approve, and even then they are only simulated, never actually "
        "run against the real machine. Prefer the least disruptive option; "
        "most findings on a real personal computer warrant monitoring, not "
        "drastic action.\n\n"
        "Always respond with ONLY a JSON object, no other text, no markdown "
        "fences, matching this schema:\n"
        "{\n"
        '  "recommended_actions": ["action_1", "action_2"],\n'
        '  "justification": "one to two sentences",\n'
        '  "requires_human_approval": true,\n'
        '  "rollback_plan": "one sentence on how this would be undone if needed"\n'
        "}"
    )

    def propose(self, incident: dict, investigator_report: dict, threat_report: dict, risk_report: dict) -> dict:
        prompt = (
            "Combined agent findings for this REAL incident:\n\n"
            f"Investigator report:\n{json.dumps(investigator_report, indent=2, default=str)}\n\n"
            f"Threat report:\n{json.dumps(threat_report, indent=2, default=str)}\n\n"
            f"Risk report:\n{json.dumps(risk_report, indent=2, default=str)}\n\n"
            "Propose the response plan. Respond with the JSON schema only."
        )
        return self.run(
            prompt,
            payload_for_fallback={
                "incident": incident,
                "threat_report": threat_report,
                "risk_report": risk_report,
            },
        )

    def _simulate(self, payload: dict) -> dict:
        threat_report = payload["threat_report"]
        risk_report = payload["risk_report"]
        category = threat_report.get("threat_category", "Benign Anomaly")
        severity = risk_report.get("severity", "low")

        actions = list(_ACTION_LIBRARY.get(category, ["monitor_only"]))

        return {
            "recommended_actions": actions,
            "justification": (
                f"Given a '{severity}' severity '{category.lower()}' finding, this is a "
                f"proportionate next step that avoids disrupting anything unnecessarily."
            ),
            "requires_human_approval": True,
            "rollback_plan": (
                "If this is confirmed to be legitimate, simply dismiss it - nothing on your "
                "real computer was actually changed, since this action was only simulated."
            ),
        }
