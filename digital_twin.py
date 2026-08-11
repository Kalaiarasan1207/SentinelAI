"""
digital_twin.py
-----------------
A lightweight "digital twin" of this computer. Instead of executing the
Response Agent's plan for real, SentinelAI first plays it out against this
simplified model to estimate containment effectiveness and any side
effects - so a human approver can see the likely outcome before committing.
Nothing here ever actually blocks a real address or touches a real process
on your machine - it is a simulation only, always.
"""

import random

_ACTION_EFFECTS = {
    "block_remote_address": {"containment": 0.6, "disruption": 0.05, "reversible": True},
    "monitor_closely": {"containment": 0.15, "disruption": 0.0, "reversible": True},
    "review_process": {"containment": 0.25, "disruption": 0.02, "reversible": True},
    "monitor_only": {"containment": 0.0, "disruption": 0.0, "reversible": True},
}


class DigitalTwin:
    """Simulates the outcome of executing a set of response actions."""

    def __init__(self, seed: int = None):
        self._rng = random.Random(seed)

    def simulate(self, incident: dict, risk_report: dict, actions: list[str]) -> dict:
        starting_risk = risk_report.get("risk_score", 50)

        combined_containment = 0.0
        combined_disruption = 0.0
        for action in actions:
            effect = _ACTION_EFFECTS.get(action, {"containment": 0.1, "disruption": 0.1, "reversible": True})
            combined_containment = 1 - (1 - combined_containment) * (1 - effect["containment"])
            combined_disruption += effect["disruption"]

        # Add a little realistic noise so results aren't perfectly deterministic
        noise = self._rng.uniform(-0.05, 0.05)
        combined_containment = min(1.0, max(0.0, combined_containment + noise))

        residual_risk = round(starting_risk * (1 - combined_containment))
        estimated_downtime_minutes = round(combined_disruption * 45)  # toy heuristic
        affected_users = round(combined_disruption * self._rng.randint(1, 25))

        return {
            "starting_risk_score": starting_risk,
            "residual_risk_score": residual_risk,
            "containment_effectiveness_pct": round(combined_containment * 100, 1),
            "estimated_downtime_minutes": estimated_downtime_minutes,
            "estimated_affected_users": affected_users,
            "actions_simulated": actions,
            "recommendation": (
                "Simulation suggests strong containment with acceptable operational impact - "
                "safe to approve."
                if combined_containment >= 0.6 and estimated_downtime_minutes <= 30
                else "Simulation suggests partial containment or notable operational impact - "
                "review carefully before approving."
            ),
        }
