"""
webapp.py
----------
A browser-based SOC dashboard for SentinelAI. Scans REAL activity on the
computer this is run on (real running processes, real network connections
via psutil) - nothing is pre-written sample data.

Run with:
    python webapp.py
then open http://127.0.0.1:5000 in a browser.

Fully free / offline by default: if no ANTHROPIC_API_KEY is set, agents run
in simulated (rule-based) mode.
"""

import math
import os
import secrets
import uuid
from functools import wraps

from flask import Flask, jsonify, request, render_template, session, redirect, url_for

import auth
from real_log_collector import collect_real_logs
from anomaly_detector import detect_anomalies
from agents import InvestigatorAgent, ThreatAgent, RiskAgent, ResponseAgent
from digital_twin import DigitalTwin

app = Flask(__name__)
# A fresh random secret key each run is fine for this local prototype (it just
# means existing sessions won't survive a server restart). For anything more
# permanent, set a fixed SENTINELAI_SECRET_KEY environment variable instead.
app.secret_key = os.environ.get("SENTINELAI_SECRET_KEY", secrets.token_hex(32))

auth.init_db()

# In-memory store for the demo. Keyed by run_id -> {..., "incidents": {incident_id: {...}}}
RUNS = {}

investigator = InvestigatorAgent()
threat_agent = ThreatAgent()
risk_agent = RiskAgent()
response_agent = ResponseAgent()


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "username" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "not authenticated"}), 401
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped


def _clean(d: dict) -> dict:
    """Strip internal bookkeeping fields before sending JSON to the browser."""
    return {k: v for k, v in d.items() if k not in ("_raw_text",)}


def _json_safe(value):
    """
    Recursively replace values that pandas/numpy produce but that are not
    valid strict JSON (NaN, Infinity, numpy scalar types) so the browser's
    fetch().json() doesn't choke on them.
    """
    if isinstance(value, float):
        return None if (math.isnan(value) or math.isinf(value)) else value
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if hasattr(value, "item"):  # numpy scalar (int64, float64, bool_, etc.)
        return _json_safe(value.item())
    return value


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        if password != confirm:
            return render_template("signup.html", error="Passwords don't match.", username=username)

        ok, message = auth.create_user(username, password)
        if not ok:
            return render_template("signup.html", error=message, username=username)

        session["username"] = username.strip()
        return redirect(url_for("index"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if auth.verify_user(username, password):
            session["username"] = username.strip()
            return redirect(url_for("index"))

        return render_template("login.html", error="Incorrect username or password.", username=username)

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("login"))


@app.route("/")
@login_required
def index():
    return render_template("index.html", username=session.get("username"))


@app.route("/api/run", methods=["POST"])
@login_required
def api_run():
    body = request.get_json(force=True) or {}
    max_incidents = int(body.get("max_incidents", 4))

    logs = collect_real_logs(max_total=300)
    incidents, _df = detect_anomalies(logs, top_n=30)
    incidents = incidents[:max_incidents]

    run_id = str(uuid.uuid4())[:8]
    run_incidents = {}

    for incident in incidents:
        investigator_report = investigator.investigate(incident)
        threat_report = threat_agent.classify(incident, investigator_report)
        risk_report = risk_agent.assess(incident, threat_report)
        response = response_agent.propose(incident, investigator_report, threat_report, risk_report)

        iid = incident["incident_id"]
        run_incidents[iid] = {
            "incident": incident,
            "investigator": _clean(investigator_report),
            "threat": _clean(threat_report),
            "risk": _clean(risk_report),
            "response": _clean(response),
            "decision": None,   # "approved" | "rejected" | None
            "twin_result": None,
        }

    is_live = investigator.is_live
    RUNS[run_id] = {
        "run_id": run_id,
        "num_logs": len(logs),
        "seed": None,
        "is_live": is_live,
        "incidents": run_incidents,
        "order": [inc["incident_id"] for inc in incidents],
    }

    return jsonify(_json_safe(_serialize_run(RUNS[run_id])))


@app.route("/api/approve", methods=["POST"])
@login_required
def api_approve():
    body = request.get_json(force=True) or {}
    run_id = body.get("run_id")
    incident_id = body.get("incident_id")
    approved = bool(body.get("approved"))

    run = RUNS.get(run_id)
    if not run or incident_id not in run["incidents"]:
        return jsonify({"error": "unknown run or incident"}), 404

    record = run["incidents"][incident_id]
    record["decision"] = "approved" if approved else "rejected"

    if approved:
        twin = DigitalTwin(seed=run.get("seed"))
        record["twin_result"] = twin.simulate(
            record["incident"], record["risk"], record["response"].get("recommended_actions", [])
        )

    return jsonify(_json_safe(record))


def _serialize_run(run: dict) -> dict:
    return {
        "run_id": run["run_id"],
        "num_logs": run["num_logs"],
        "seed": run["seed"],
        "is_live": run["is_live"],
        "model": investigator.model,
        "order": run["order"],
        "incidents": run["incidents"],
    }


if __name__ == "__main__":
    app.run(debug=True, port=5000)
