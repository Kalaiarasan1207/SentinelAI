"""
SentinelAI — Autonomous Multi-Agent Cybersecurity Threat Detection and
Response Platform (prototype)

Scans REAL activity on the computer this is run on (real processes, real
network connections) - nothing here is pre-written sample data.

Usage:
    python main.py                    # interactive demo, asks for approval per incident
    python main.py --auto-approve     # non-interactive demo, auto-approves every response
    python main.py --max-logs 200     # collect fewer/more real log entries
    python main.py --max-incidents 2  # limit how many flagged incidents go through the agents

Requires:
    pip install -r requirements.txt

For live LLM-powered agents, set an API key first:
    export ANTHROPIC_API_KEY=sk-ant-...
Without a key, agents automatically fall back to deterministic simulated
reasoning so the full pipeline still runs end to end, for free.
"""

import argparse

from orchestrator import run_pipeline


def main():
    parser = argparse.ArgumentParser(description="Run the SentinelAI prototype pipeline on real local activity.")
    parser.add_argument("--max-logs", type=int, default=300, help="Max real log entries to collect from this machine.")
    parser.add_argument("--max-incidents", type=int, default=4, help="Max incidents sent to the agent pipeline.")
    parser.add_argument("--auto-approve", action="store_true", help="Skip human approval prompt (auto-approve).")
    parser.add_argument("--seed", type=int, default=None, help="Random seed for the digital twin's simulation noise.")
    args = parser.parse_args()

    run_pipeline(
        max_logs=args.max_logs,
        max_incidents_to_investigate=args.max_incidents,
        auto_approve=args.auto_approve,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()
