let currentRun = null;

const el = (sel) => document.querySelector(sel);
const queueEl = el("#queue");
const runBtn = el("#runBtn");

const ACTION_LABELS = {
  block_remote_address: "Block the remote address (simulated)",
  monitor_closely: "Watch this process closely",
  review_process: "Flag this process for manual review",
  monitor_only: "Keep watching — no action taken yet",
};

function severityOf(record) {
  return (record.risk && record.risk.severity) || "low";
}

function agentSourceLabel(record) {
  const sources = [record.investigator, record.threat, record.risk]
    .map((r) => (r && r._source ? String(r._source) : null))
    .filter(Boolean);
  const live = sources.some((s) => s === "llm");
  return live ? "live" : "simulated";
}

function shortIncidentId(iid) {
  return "F-" + String(iid).toUpperCase();
}

function renderAiTechBar(run) {
  const valueEl = el("#aiTechValue");
  if (run.is_live) {
    valueEl.innerHTML = `<strong>Live AI Reasoning</strong> — LLM: Anthropic Claude (<span class="mono-inline">${run.model}</span>)`;
    valueEl.className = "ai-tech-value live";
  } else {
    valueEl.innerHTML = `<strong>Simulated Reasoning</strong> — rule-based agent logic (no live API key configured)`;
    valueEl.className = "ai-tech-value sim";
  }
}

function renderModePill(run) {
  const pill = el("#modePill");
  if (run.is_live) {
    pill.className = "mode-pill live";
    pill.innerHTML = `<span class="dot"></span> Live AI Reasoning`;
  } else {
    pill.className = "mode-pill sim";
    pill.innerHTML = `<span class="dot"></span> Simulated Reasoning`;
  }
}

function computeStats(run) {
  const records = run.order.map((iid) => run.incidents[iid]);
  const flagged = records.filter((r) => (r.threat.threat_category || "") !== "Benign Anomaly").length;
  const critical = records.filter((r) => severityOf(r) === "critical").length;
  const awaiting = records.filter((r) => r.decision === null).length;
  const approved = records.filter((r) => r.decision === "approved").length;
  const avgRisk = records.length
    ? Math.round(records.reduce((sum, r) => sum + (r.risk.risk_score || 0), 0) / records.length)
    : 0;
  return { flagged, critical, awaiting, approved, avgRisk };
}

function renderStats(run) {
  el("#statsRow").style.display = "flex";
  const s = computeStats(run);
  el("#statLogs").textContent = run.num_logs;
  el("#statThreats").textContent = s.flagged;
  el("#statCritical").textContent = s.critical;
  el("#statAwaiting").textContent = s.awaiting;
}

function whyDetectedText(record) {
  const inc = record.incident;
  const log = inc.representative_log || {};
  return `<strong>${log.process || "This process"}</strong> behaved differently from everything else running on this computer right now.`;
}

function actionChips(actions) {
  return (actions || [])
    .map((a) => `<span class="action-chip">${ACTION_LABELS[a] || a}<span class="action-chip-code">${a}</span></span>`)
    .join("");
}

function confidenceBar(conf) {
  const pct = Math.round((conf || 0) * 100);
  return `<span class="confidence-bar"><span style="width:${pct}%"></span></span> ${pct}%`;
}

function gaugeHTML(twin) {
  const before = twin.starting_risk_score;
  const after = twin.residual_risk_score;
  const containment = twin.containment_effectiveness_pct;

  return `
    <div class="twin">
      <div class="twin-title">Digital Twin Preview (simulation only)</div>
      <div class="gauge-labels"><span>Before: ${before}</span><span>After: ${after}</span></div>
      <div class="gauge-track" style="margin-top:6px;">
        <div class="gauge-fill" style="width:${after}%"></div>
        <div class="gauge-marker" style="left:${before}%"></div>
      </div>
      <div class="twin-meta">
        <div class="item"><div class="v">${containment}%</div><div class="k">Containment</div></div>
        <div class="item"><div class="v">${twin.estimated_downtime_minutes}m</div><div class="k">Disruption</div></div>
        <div class="item"><div class="v">${after}/100</div><div class="k">Risk After</div></div>
      </div>
      <div class="twin-safe-note">✓ Nothing on this computer was actually changed.</div>
    </div>
  `;
}

function decisionHTML(record) {
  if (record.decision === "approved") {
    return `
      <div class="approval-box">
        <div class="decision-flag approved">✓ Approved</div>
      </div>
      ${record.twin_result ? gaugeHTML(record.twin_result) : ""}
    `;
  }
  if (record.decision === "rejected") {
    return `
      <div class="approval-box">
        <div class="decision-flag rejected">✕ Rejected</div>
      </div>
    `;
  }
  return `
    <div class="approval-box">
      <div class="decision-row">
        <button class="btn btn-approve" data-action="approve" data-id="">Approve</button>
        <button class="btn btn-reject" data-action="reject" data-id="">Reject</button>
      </div>
    </div>
  `;
}

function statusLabel(record) {
  if (record.decision === "approved") return "Response Approved";
  if (record.decision === "rejected") return "Response Rejected";
  return "Awaiting Analyst Approval";
}

function cardHTML(record) {
  const sev = severityOf(record);
  const inc = record.incident;
  const log = inc.representative_log || {};

  return `
    <div class="agent-investigation-block" data-id="${inc.incident_id}">
      <div class="card sev-${sev}">
        <div class="card-head">
          <div class="card-head-left">
            <span class="sev-dot sev-${sev}"></span>
            <div>
              <div class="host-line">${log.process || "unknown process"}</div>
              <div class="incident-id">${shortIncidentId(inc.incident_id)} · checked by: ${agentSourceLabel(record)} AI</div>
            </div>
          </div>
          <div style="text-align:right;">
            <span class="sev-badge sev-${sev}">${sev}</span>
            <div class="status-tag ${record.decision || "pending"}">${statusLabel(record)}</div>
          </div>
        </div>

        <div class="card-body">
          <div class="detail-section">
            <div class="section-value">${whyDetectedText(record)} ${record.investigator.summary || ""}</div>
          </div>

          <div class="detail-section">
            <div class="section-label">${record.threat.threat_category || "Unclassified"} &nbsp;·&nbsp; Risk ${record.risk.risk_score}/100 &nbsp;·&nbsp; ${confidenceBar(record.threat.confidence)} confidence</div>
            <div class="section-value muted-text">${record.threat.plain_explanation || ""}</div>
          </div>

          <div class="detail-section">
            <div class="actions-list">${actionChips(record.response.recommended_actions)}</div>
          </div>

          ${decisionHTML(record)}
        </div>
      </div>
    </div>
  `;
}

function renderQueue(run) {
  if (run.order.length === 0) {
    queueEl.innerHTML = `<div class="empty-state">Nothing unusual was flagged in this scan.</div>`;
    return;
  }
  queueEl.innerHTML = run.order.map((iid) => cardHTML(run.incidents[iid])).join("");

  queueEl.querySelectorAll("button[data-action]").forEach((btn) => {
    const block = btn.closest(".agent-investigation-block");
    btn.dataset.id = block.dataset.id;
    btn.addEventListener("click", onDecision);
  });
}

function renderSummary(run) {
  const allDecided = run.order.every((iid) => run.incidents[iid].decision !== null);
  el("#summarySection").style.display = allDecided ? "block" : "none";
  if (!allDecided) return;

  el("#summaryBody").innerHTML = run.order
    .map((iid) => {
      const r = run.incidents[iid];
      const sev = severityOf(r);
      const residual = r.twin_result ? r.twin_result.residual_risk_score : "-";
      const decisionLabel = r.decision === "approved" ? "✓ Approved" : "✕ Rejected";
      const log = r.incident.representative_log || {};
      return `<tr>
        <td>${shortIncidentId(iid)}</td>
        <td>${log.process || "-"}</td>
        <td>${r.threat.threat_category || "-"}</td>
        <td style="color:var(--sev-${sev})">${sev}</td>
        <td>${decisionLabel}</td>
        <td>${residual}</td>
      </tr>`;
    })
    .join("");
}

async function onDecision(e) {
  const btn = e.currentTarget;
  const incidentId = btn.dataset.id;
  const approved = btn.dataset.action === "approve";

  const box = btn.closest(".approval-box");
  box.querySelector(".decision-row").innerHTML = `<span class="decision-flag" style="color:var(--text-muted)">Processing decision…</span>`;

  const res = await fetch("/api/approve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ run_id: currentRun.run_id, incident_id: incidentId, approved }),
  });
  const record = await res.json();
  currentRun.incidents[incidentId] = record;

  renderQueue(currentRun);
  renderStats(currentRun);
  renderSummary(currentRun);
}

async function onRun() {
  runBtn.disabled = true;
  runBtn.textContent = "Scanning…";
  el("#summarySection").style.display = "none";
  el("#processingBanner").style.display = "flex";
  queueEl.innerHTML = "";

  try {
    const res = await fetch("/api/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        max_incidents: el("#fMax").value,
      }),
    });
    const run = await res.json();
    currentRun = run;
    renderModePill(run);
    renderAiTechBar(run);
    renderStats(run);
    renderQueue(run);
    renderSummary(run);
  } catch (err) {
    queueEl.innerHTML = `<div class="empty-state">Something went wrong scanning this computer. Check the terminal running webapp.py for details.</div>`;
    console.error(err);
  } finally {
    el("#processingBanner").style.display = "none";
    runBtn.disabled = false;
    runBtn.textContent = "Scan This Computer";
  }
}

runBtn.addEventListener("click", onRun);
