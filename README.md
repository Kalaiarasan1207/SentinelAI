# SentinelAI — Autonomous Multi-Agent Cybersecurity Threat Detection and Response Platform

A working Python prototype that scans **real, live activity on your own computer**
(real running processes, real network connections) and runs it through an
agentic pipeline:

```
Real Activity Collection (this computer)
        |
ML Anomaly Detection
        |
Multi-Agent System
    |    |    |
Investigator  Threat  Risk   Agents
    |    |    |
Response Agent
        |
Human Approval
        |
Digital Twin (simulation only)
        |
SOC Dashboard
```

Nothing here is pre-written sample data, and nothing here ever actually
blocks, disconnects, or changes anything on your real machine - every
proposed action is simulated only, after a human approves it.

## What this prototype actually does

1. **`real_log_collector.py`** — collects real activity right now, via
   `psutil`: every network connection with a real remote peer, plus a
   sample of currently running processes. No synthetic/fake data.
2. **`anomaly_detector.py`** — an `IsolationForest` (unsupervised ML) scores
   every collected entry and clusters related events into a short list of
   candidate findings. This is classical ML, not an LLM — it's the cheap
   first-pass filter that decides what's worth an agent's attention.
3. **`agents/`** — four Claude-powered agents, each with a narrow job:
   - `InvestigatorAgent` — describes what a process is actually doing, in
     plain language, without claiming to know intent.
   - `ThreatAgent` — classifies the finding using honest, evidence-based
     categories (External Connection, High Connection Fan-Out,
     Elevated-Privilege Activity, Benign Anomaly) - not named attacks it
     can't actually verify.
   - `RiskAgent` — turns the classification into a 0–100 risk score.
   - `ResponseAgent` — proposes a proportionate next step. **It never
     executes anything itself.**
4. **Human Approval** — every proposed response is gated behind an explicit
   approval step, in the terminal or the web dashboard. Nothing in this
   system auto-executes.
5. **`digital_twin.py`** — before anything would happen for real, this
   simulates the *effect* of the approved action (containment %, estimated
   disruption) so the approver can see a projected outcome. **It never
   touches anything real.**
6. **`dashboard.py`** / the web dashboard — renders everything live, either
   in the terminal (`rich`) or in a browser (Flask).

## Setup

```bash
cd sentinelai
pip install -r requirements.txt
```

No API key, no billing, no paid services required. Agents default to
**simulated mode** — deterministic, rule-based reasoning that mimics what
an LLM-based agent would conclude, using the real evidence available
(is the remote address external, does the process run with elevated
privileges, how many distinct remote addresses did it contact).

### Optional: live Claude reasoning

```bash
pip install anthropic
export ANTHROPIC_API_KEY=sk-ant-...   # requires a funded console.anthropic.com account
```

If either the key or the package is missing, or a live call ever errors
out, each agent falls back to its simulated response automatically.

## Running it (terminal version)

```bash
python main.py                    # interactive, asks for approval per finding
python main.py --auto-approve     # non-interactive demo
python main.py --max-logs 200     # collect fewer/more real entries
python main.py --max-incidents 2  # limit how many findings go through the agents
```

## Running it (web dashboard version)

```bash
python webapp.py
```

Then open **http://127.0.0.1:5000**. You'll be asked to sign in (click
"Create one" to make an account — stored locally, hashed, never plain
text). Once signed in, click **Scan This Computer** to collect real
activity from your machine right now, then approve or reject each finding.

### A note on permissions (Windows)

`psutil` can see your own processes and connections without any special
permissions. Running your terminal **as Administrator** lets it see a
fuller picture (connections belonging to other users' processes / system
services) — not required, just more complete if you want it.

## Deploying it online (free, no credit card)

The web dashboard can be deployed to [Render](https://render.com)'s free
tier using the included `render.yaml` Blueprint — see the file for the
build/start commands. Note: since this version scans the *server's own*
process/connection list rather than a laptop's, what it finds when
deployed will reflect Render's container, not your personal computer —
this project is primarily meant to be run locally for that reason.

## Design notes / talking points for your writeup or demo

- **Why real data instead of synthetic scenarios:** it's more convincing
  and more honest — every finding reflects genuinely live activity on the
  machine, not a scripted "gotcha" moment. The tradeoff is that most
  findings will be legitimate software, which is exactly why every agent
  is written to avoid overclaiming malicious intent it can't verify.
- **Why ML first, then agents:** IsolationForest runs over every entry in
  milliseconds and needs no labeled attack data. It's the funnel that
  keeps LLM calls (slower, costlier, better at *reasoning*) focused on the
  handful of entries that actually look statistically unusual.
- **Why evidence-based categories instead of named attacks:** claiming to
  have detected "Brute Force" or "Data Exfiltration" from real background
  telemetry — with no threat-intelligence database and no ground truth —
  would be an overclaim. The categories used here (External Connection,
  High Connection Fan-Out, Elevated-Privilege Activity, Benign Anomaly)
  are only ever things the collected evidence can actually support.
- **Why a human approval gate, and why the Response Agent never executes
  anything:** this is the core safety property of the whole system, and it
  matters even more with real data — nothing on your actual computer is
  ever touched. Every action is proposed, then simulated, never executed.
- **Why simulate before "acting" (Digital Twin):** even after approval,
  nothing real happens — the Digital Twin only projects what *would*
  happen, which is what makes it safe to demo against a real, live machine
  in the first place.

## Extending this into a "real" production system

This prototype intentionally monitors one real machine via `psutil` so it
runs safely and freely, with no live infrastructure at risk. A production
version would swap in:

| Prototype piece | Production equivalent |
|---|---|
| `real_log_collector.py` | Real SIEM/EDR feed across many hosts (Splunk, Elastic, Sentinel) via API/Kafka |
| `IsolationForest` | Same idea, or a supervised model trained on labeled incidents |
| Evidence-based categories | A real threat-intelligence feed / MITRE ATT&CK mapping with actual corroborating signals |
| CLI/web approval | Slack/Teams approval workflow or SOAR ticketing integration |
| `digital_twin.py` | An actual network/asset graph reflecting real topology |
| Response actions (simulated only) | Real EDR/firewall API calls, still gated by the same approval step |

## File structure

```
sentinelai/
├── main.py                  # CLI entry point
├── orchestrator.py          # Wires the full pipeline together (CLI version)
├── webapp.py                # Flask entry point (web dashboard version)
├── auth.py                  # SQLite/Postgres-backed username/password auth
├── real_log_collector.py    # Collects REAL activity via psutil
├── anomaly_detector.py      # IsolationForest-based ML anomaly detection
├── digital_twin.py          # Simulates response-action outcomes (never real)
├── dashboard.py             # Rich-based terminal SOC dashboard rendering
├── agents/
│   ├── base_agent.py        # Shared Claude API wrapper + simulated fallback
│   ├── investigator_agent.py
│   ├── threat_agent.py
│   ├── risk_agent.py
│   └── response_agent.py
├── templates/
│   ├── index.html           # Web dashboard page
│   ├── login.html           # Sign-in page
│   └── signup.html          # Account creation page
├── static/
│   ├── style.css            # Web dashboard + auth page styling
│   └── app.js                # Web dashboard frontend logic
├── render.yaml               # Render Blueprint for free deployment
├── requirements.txt
└── README.md
```
