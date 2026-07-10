# SentinelAI — Software Architecture Document (Sprint 0)

**Autonomous Multi-Agent Cybersecurity Threat Detection and Response Platform**

| | |
|---|---|
| Document Type | Software Architecture Document (SAD) |
| Sprint | Sprint 0 — Discovery, Architecture & Planning |
| Status | Draft v1.0 |
| Classification | Internal / Engineering |
| Prepared For | SentinelAI Engineering Team |

---

## Table of Contents
1. Executive Summary
2. Problem Statement
3. Vision Statement
4. Project Objectives
5. Scope
6. Stakeholders
7. Functional Requirements
8. Non-Functional Requirements
9. User Stories
10. Use Case Diagram
11. System Architecture
12. High-Level Architecture Diagram
13. Component Architecture
14. Agent Architecture
15. LangGraph Workflow Design
16. Complete Data Flow Diagram
17. API Design
18. PostgreSQL Database Design
19. OpenSearch Index Design
20. ChromaDB Knowledge Collection Design
21. RAG Pipeline Architecture
22. Security Architecture
23. Logging Strategy
24. Error Handling Strategy
25. Folder Structure
26. Coding Standards
27. Git Branch Strategy
28. Sprint Roadmap
29. Risks and Mitigation
30. Future Enhancements
31. Deployment Architecture
32. Sequence Diagrams
33. Class Diagrams
34. State Diagrams
35. README Structure
36. Final Development Checklist

---

## 1. Executive Summary

SentinelAI is a locally-hosted, zero-cost, enterprise-grade **Autonomous Multi-Agent Cybersecurity Threat Detection and Response Platform**. It ingests security telemetry (logs, events, network artifacts), applies rule-based and statistical anomaly detection, and hands off suspicious findings to a coordinated team of specialized AI agents built on **LangGraph**. These agents investigate the incident, enrich it with threat intelligence retrieved via a **RAG pipeline** (MITRE ATT&CK, Sigma Rules, CISA Advisories, NVD CVE), recommend mitigation actions, and generate a professional, human-readable Security Incident Report — all without any paid API dependency, using **Ollama + Llama 3.2 (3B)** as the local inference engine.

The platform is designed to resemble the operational shape of a real **Security Operations Center (SOC)**: a detection layer, an intelligence layer, an autonomous reasoning layer, and a reporting/response layer, backed by durable storage (PostgreSQL for structured state, OpenSearch for log/event search, ChromaDB for vectorized knowledge).

Sprint 0 delivers no application code. It delivers the architecture, contracts, diagrams, and standards required so that Sprint 1 onward is pure, low-ambiguity implementation.

---

## 2. Problem Statement

Modern Security Operations Centers face three compounding problems:

1. **Alert Fatigue** — Traditional SIEM/SOAR tooling generates a high volume of low-fidelity alerts. Analysts spend more time triaging noise than investigating real threats.
2. **Fragmented Investigation Workflow** — Correlating a raw log event with threat intelligence (MITRE techniques, known CVEs, Sigma detections) is manual, slow, and requires cross-referencing multiple disconnected knowledge sources.
3. **Cost and Data-Sovereignty Constraints** — Most AI-assisted SOC tooling on the market depends on paid, cloud-hosted LLM APIs, which is unacceptable for organizations with strict data residency rules, air-gapped environments, or limited budgets (including academic/final-year-project contexts).

There is no widely available, fully local, multi-agent system that can autonomously go from **raw log → detected anomaly → investigated incident → mitigation plan → report**, using only free and self-hosted components.

---

## 3. Vision Statement

> "To build a fully autonomous, locally-deployable AI security analyst team that can watch, think, and respond to cyber threats the way a Tier-1/Tier-2 SOC analyst would — without depending on the cloud, without licensing costs, and without human bottlenecks for the first pass of triage and investigation."

SentinelAI aims to demonstrate that a small local LLM (Llama 3.2 3B), when orchestrated correctly through specialized agents and grounded with retrieval-augmented knowledge, can deliver credible, explainable, enterprise-style SOC outcomes.

---

## 4. Project Objectives

| # | Objective | Success Metric |
|---|---|---|
| O1 | Detect suspicious activity from log/event streams | Detection pipeline flags known malicious patterns (Sigma-rule matches, IsolationForest outliers) |
| O2 | Autonomously investigate flagged incidents using multiple cooperating agents | End-to-end LangGraph run completes without human intervention |
| O3 | Ground all AI reasoning in real cybersecurity knowledge (not hallucination) | RAG-retrieved MITRE/CVE/Sigma context cited in every report |
| O4 | Recommend actionable, prioritized mitigation steps | Every incident report includes a mitigation plan with severity-ranked actions |
| O5 | Produce professional, exportable security reports | Reports generated in Markdown/PDF matching SOC incident-report conventions |
| O6 | Run 100% locally with zero paid dependencies | No API keys, no billed cloud services required anywhere in the stack |
| O7 | Be secure and access-controlled itself | JWT auth, RBAC, and audit logging implemented on the platform's own API |
| O8 | Be modular and extensible | New agents, detection rules, or knowledge sources addable without core rewrites |

---

## 5. Scope

### 5.1 In Scope
- Ingestion of structured/semi-structured security logs (syslog-like, JSON, CSV samples, sample EDR/firewall logs)
- Rule-based detection using **Sigma Rules**
- Statistical anomaly detection using **Isolation Forest**
- Multi-agent orchestration via **LangGraph**
- RAG-based knowledge retrieval from MITRE ATT&CK, Sigma Rule repository, CISA Advisories, NVD CVE data (all loaded/indexed locally into ChromaDB)
- Local LLM inference via **Ollama** running **Llama 3.2 (3B)**
- Automated mitigation recommendation generation
- Automated report generation (Markdown → PDF)
- REST API (FastAPI) exposing platform capabilities
- React + TypeScript + Tailwind SOC-style dashboard (incident list, incident detail, agent trace viewer, report viewer)
- PostgreSQL for relational/state data, OpenSearch for log indexing/search
- Authentication, authorization (RBAC), and audit logging on the platform itself

### 5.2 Out of Scope
- Real-time packet capture / network traffic interception (no NIDS sensor deployment)
- Automated *active* response (e.g., auto-blocking IPs, killing processes) in v1 — response is advisory only in Sprint Roadmap phases 1–4
- YARA rule execution (documented as a **future extension** only)
- Multi-tenant SaaS hosting, billing, or cloud deployment
- Integration with paid threat-intel feeds (e.g., paid VirusTotal, paid Recorded Future)
- Mobile application
- Non-English log/report support (v1)

---

## 6. Stakeholders

| Stakeholder | Interest / Role |
|---|---|
| Project Owner / Developer | Designs, builds, and maintains the system end-to-end |
| Academic Evaluator / Reviewer (if final-year project) | Assesses architecture quality, correctness, and innovation |
| SOC Analyst (persona) | End user of the dashboard; consumes incidents, investigations, reports |
| SOC Manager (persona) | Reviews aggregated reports, trends, and system health |
| Security Auditor (persona) | Consumes audit logs, verifies RBAC and traceability |
| Open Source Community (future) | Potential contributors extending detection rules / agents |

---

## 7. Functional Requirements

| ID | Requirement |
|---|---|
| FR-1 | System shall ingest log data from file upload, directory watch, or simulated feed |
| FR-2 | System shall normalize ingested logs into a common internal schema |
| FR-3 | System shall evaluate normalized logs against Sigma rules |
| FR-4 | System shall run Isolation Forest anomaly scoring on numerical/behavioral log features |
| FR-5 | System shall raise an **Incident** when detection confidence exceeds threshold |
| FR-6 | System shall trigger a LangGraph multi-agent workflow per incident |
| FR-7 | System shall retrieve relevant MITRE ATT&CK techniques, CVEs, Sigma context, and CISA advisories via RAG for the incident |
| FR-8 | System shall produce a structured investigation summary (root cause hypothesis, affected assets, technique mapping) |
| FR-9 | System shall generate a ranked mitigation/response plan |
| FR-10 | System shall generate a downloadable incident report (Markdown/PDF) |
| FR-11 | System shall expose all functionality via documented REST APIs |
| FR-12 | System shall provide a dashboard to view incidents, investigation traces, and reports |
| FR-13 | System shall authenticate users via JWT and enforce RBAC (Admin, Analyst, Viewer) |
| FR-14 | System shall log all security-relevant actions to an audit trail |
| FR-15 | System shall allow manual re-investigation / re-run of an agent workflow on an incident |

---

## 8. Non-Functional Requirements

| Category | Requirement |
|---|---|
| Performance | Single incident investigation (detection → report) completes in ≤ 90s on commodity hardware (CPU-only, 16GB RAM) |
| Scalability | Architecture must support horizontal scaling of detection workers and stateless FastAPI instances |
| Availability | Core services should support graceful degradation (e.g., RAG unavailable → investigation proceeds with reduced context, flagged as such) |
| Portability | 100% runnable via Docker Compose on a local machine, no internet dependency after initial model/dataset pull |
| Security | All API endpoints authenticated; secrets never hardcoded; audit trail immutable (append-only) |
| Maintainability | Modular agent design; each agent independently testable |
| Observability | Structured logs, correlation IDs per incident, agent-level tracing |
| Cost | Zero paid API/service dependency — Ollama local inference only |
| Explainability | Every AI-generated conclusion must cite the retrieved knowledge source(s) used |
| Usability | Dashboard must present incident severity, timeline, and report in under 3 clicks from login |

---

## 9. User Stories

**Analyst Persona**
- As an Analyst, I want to see a prioritized incident queue so that I can focus on the highest-severity threats first.
- As an Analyst, I want to view the full agent investigation trace so that I can verify the AI's reasoning before acting.
- As an Analyst, I want to download a polished incident report so that I can share it with management or compliance.
- As an Analyst, I want to trigger a re-investigation with updated context so that I can validate findings after new evidence appears.

**SOC Manager Persona**
- As a SOC Manager, I want an aggregated dashboard of incidents by severity/technique so that I can spot trends over time.
- As a SOC Manager, I want exportable reports so that I can present them to leadership or auditors.

**Admin Persona**
- As an Admin, I want to manage user roles (RBAC) so that only authorized staff can view sensitive incidents.
- As an Admin, I want to review audit logs so that I can trace any action taken on the platform.

**System / Platform**
- As the System, I want to detect anomalies automatically from ingested logs so that no manual monitoring is required.
- As the System, I want to ground every AI conclusion in retrieved knowledge so that outputs are explainable, not hallucinated.

---

## 10. Use Case Diagram (PlantUML)

```plantuml
@startuml
left to right direction
actor Analyst
actor "SOC Manager" as Manager
actor Admin
actor "SentinelAI Core" as System

rectangle SentinelAI {
  usecase "Login (JWT)" as UC1
  usecase "View Incident Queue" as UC2
  usecase "View Incident Detail" as UC3
  usecase "View Agent Investigation Trace" as UC4
  usecase "Download Incident Report" as UC5
  usecase "Trigger Re-Investigation" as UC6
  usecase "View Aggregated Analytics" as UC7
  usecase "Manage Users & Roles (RBAC)" as UC8
  usecase "View Audit Logs" as UC9
  usecase "Ingest Logs" as UC10
  usecase "Run Detection (Sigma + IsolationForest)" as UC11
  usecase "Run Multi-Agent Investigation" as UC12
  usecase "Generate Report" as UC13
}

Analyst --> UC1
Analyst --> UC2
Analyst --> UC3
Analyst --> UC4
Analyst --> UC5
Analyst --> UC6

Manager --> UC1
Manager --> UC7
Manager --> UC5

Admin --> UC1
Admin --> UC8
Admin --> UC9

System --> UC10
System --> UC11
System --> UC12
System --> UC13

UC11 ..> UC12 : <<include>>
UC12 ..> UC13 : <<include>>
@enduml
```

---

## 11. System Architecture

SentinelAI follows a **layered, event-driven, multi-agent architecture**:

1. **Ingestion Layer** — receives raw logs (file upload / watched directory / simulated feed), normalizes them.
2. **Detection Layer** — Sigma rule engine + Isolation Forest anomaly scoring produce candidate Incidents.
3. **Orchestration Layer (LangGraph)** — a stateful graph of specialized agents processes each Incident.
4. **Knowledge Layer (RAG)** — ChromaDB-backed retrieval over MITRE ATT&CK, Sigma, CISA, NVD CVE corpora, used by agents during investigation.
5. **Inference Layer** — Ollama serving Llama 3.2 (3B) locally; all agents call this single local inference endpoint.
6. **Persistence Layer** — PostgreSQL (relational state: incidents, users, reports, audit), OpenSearch (log/event search & analytics).
7. **API Layer (FastAPI)** — exposes all functionality as REST, secured with JWT + RBAC.
8. **Presentation Layer (React + TS + Tailwind)** — SOC analyst dashboard.

Each layer is independently deployable as a container, communicating over well-defined REST/internal contracts, enabling horizontal scaling of stateless components (API, detection workers) independent of stateful components (databases).

---

## 12. High-Level Architecture Diagram (Mermaid)

```mermaid
flowchart TB
    subgraph Client["Presentation Layer"]
        UI["React + TypeScript + Tailwind\nSOC Dashboard"]
    end

    subgraph API["API Layer (FastAPI)"]
        GW["REST API Gateway\nJWT Auth + RBAC"]
    end

    subgraph Ingestion["Ingestion Layer"]
        ING["Log Ingestion Service\n(file/dir/feed)"]
        NORM["Log Normalizer"]
    end

    subgraph Detection["Detection Layer"]
        SIGMA["Sigma Rule Engine"]
        ISO["Isolation Forest\nAnomaly Model"]
    end

    subgraph Orchestrator["Agentic Orchestration Layer (LangGraph)"]
        A1["Log Collector Agent"]
        A2["Threat Detection Agent"]
        A3["Threat Intelligence Agent"]
        A4["Investigation Agent"]
        A5["Response Planner Agent"]
        A6["Report Generator Agent"]
    end

    subgraph Knowledge["Knowledge / RAG Layer"]
        CHROMA[("ChromaDB\nVector Store")]
        MITRE["MITRE ATT&CK"]
        SIGMAKB["Sigma Rules KB"]
        CISA["CISA Advisories"]
        NVD["NVD CVE DB"]
    end

    subgraph Inference["Local Inference Layer"]
        OLLAMA["Ollama\nLlama 3.2 (3B)"]
    end

    subgraph Storage["Persistence Layer"]
        PG[("PostgreSQL\nRelational State")]
        OS[("OpenSearch\nLog Index & Search")]
    end

    UI <--> GW
    GW <--> ING
    GW <--> PG
    GW --> Orchestrator
    ING --> NORM --> OS
    NORM --> SIGMA
    NORM --> ISO
    SIGMA --> A2
    ISO --> A2
    A1 --> A2 --> A3 --> A4 --> A5 --> A6
    A3 <--> CHROMA
    MITRE --> CHROMA
    SIGMAKB --> CHROMA
    CISA --> CHROMA
    NVD --> CHROMA
    A2 --> OLLAMA
    A3 --> OLLAMA
    A4 --> OLLAMA
    A5 --> OLLAMA
    A6 --> OLLAMA
    A6 --> PG
    A4 --> OS
    GW --> PG
```

---

## 13. Component Architecture

| Component | Responsibility | Tech |
|---|---|---|
| **Ingestion Service** | Accepts logs, validates schema, normalizes to internal event model | FastAPI, Pydantic |
| **Detection Engine** | Runs Sigma matching + Isolation Forest scoring, emits Incident objects | Python, `sigma-cli`/pySigma, scikit-learn |
| **Orchestrator** | Executes the LangGraph state graph per Incident, manages agent handoffs, retries, checkpointing | LangGraph, LangChain |
| **Knowledge Service** | Manages ChromaDB collections, embedding pipeline, retrieval API | ChromaDB, LangChain retrievers |
| **Inference Gateway** | Thin wrapper around Ollama's local API; used by all agents uniformly | Ollama REST API |
| **Report Service** | Renders investigation + mitigation output into Markdown/PDF templates | Jinja2 / WeasyPrint (or Markdown-only, no paid tools) |
| **Auth Service** | Issues/validates JWTs, enforces RBAC policies | FastAPI + `python-jose`/`passlib` |
| **Audit Service** | Appends immutable audit records for every sensitive action | PostgreSQL append-only table |
| **Dashboard** | SOC-style UI: incident queue, detail view, agent trace viewer, reports | React, TypeScript, Tailwind CSS |
| **Search Index** | Stores raw/normalized logs for fast full-text/time-range search | OpenSearch |
| **Relational Store** | Stores incidents, users, roles, reports, audit logs, agent run metadata | PostgreSQL |

---

## 14. Agent Architecture

All agents share a common contract: they receive a typed **AgentState** slice (LangGraph shared state), perform their task using the local LLM (Ollama/Llama 3.2 3B) plus any deterministic tools, and return an updated state slice plus a status flag (`success`, `partial`, `failed`).

### 14.1 Log Collector Agent
- **Responsibilities:** Gather the relevant raw and normalized log entries tied to a detection trigger; assemble the initial evidence bundle (timestamps, source IPs/hosts, user accounts, process/command data).
- **Inputs:** Detection trigger event (Sigma match ID or Isolation Forest anomaly ID), OpenSearch query access.
- **Outputs:** `EvidenceBundle` (structured JSON: raw logs, normalized logs, related events within a time window).
- **Internal Workflow:** (1) Parse trigger → (2) Query OpenSearch for a correlation time-window around the trigger → (3) Deduplicate/sort events → (4) Package as EvidenceBundle → (5) Pass to Threat Detection Agent.
- **Failure Handling:** If OpenSearch is unreachable, retries with exponential backoff (max 3); on persistent failure, marks state `partial` and forwards only the original trigger event, flagging "reduced evidence" for downstream agents and the final report.

### 14.2 Threat Detection Agent
- **Responsibilities:** Confirm/classify the nature of the detection (true positive candidate vs. likely benign), assign a preliminary severity and confidence score, map raw indicators to a hypothesis of attack type.
- **Inputs:** `EvidenceBundle`, Sigma rule metadata, Isolation Forest anomaly score.
- **Outputs:** `DetectionAssessment` (classification, confidence score, preliminary severity, candidate attack categories).
- **Internal Workflow:** (1) Combine rule-based + statistical signals → (2) Prompt local LLM with structured evidence to reason about plausibility → (3) Assign confidence score → (4) If confidence below threshold, mark as "monitor only" and short-circuit the graph; else continue to Threat Intelligence Agent.
- **Failure Handling:** If LLM inference times out, falls back to rule-based-only classification (Sigma severity field) and flags "LLM assessment unavailable" in the state.

### 14.3 Threat Intelligence Agent
- **Responsibilities:** Enrich the assessed incident with external knowledge — MITRE ATT&CK technique mapping, related CVEs, matching Sigma rule documentation, relevant CISA advisories — via the RAG pipeline.
- **Inputs:** `DetectionAssessment`, candidate attack categories/keywords.
- **Outputs:** `IntelligenceContext` (retrieved MITRE techniques with IDs, related CVEs with CVSS scores, matched advisories, source citations).
- **Internal Workflow:** (1) Formulate retrieval queries from assessment keywords → (2) Query ChromaDB collections (MITRE, Sigma, CISA, NVD) → (3) Rank/filter top-k relevant chunks → (4) Synthesize into structured context with citations → (5) Forward to Investigation Agent.
- **Failure Handling:** If ChromaDB or an individual collection is unavailable, proceeds with whichever collections responded, and explicitly marks missing knowledge sources as "unavailable" rather than fabricating content.

### 14.4 Investigation Agent
- **Responsibilities:** Synthesize evidence + intelligence context into a coherent root-cause narrative: what happened, what technique(s) were likely used, what assets/accounts are affected, timeline reconstruction.
- **Inputs:** `EvidenceBundle`, `DetectionAssessment`, `IntelligenceContext`.
- **Outputs:** `InvestigationSummary` (narrative, timeline, affected assets, mapped MITRE techniques, confidence-annotated conclusions).
- **Internal Workflow:** (1) Build a structured reasoning prompt combining all prior state → (2) Local LLM generates a draft investigation narrative → (3) Cross-check narrative claims against retrieved citations (basic consistency check) → (4) Finalize summary; flag any claim not traceable to evidence/intelligence as "low confidence."
- **Failure Handling:** If synthesis fails validation (e.g., hallucinated technique not present in retrieved context), the agent re-prompts once with stricter grounding instructions; if it still fails, the summary is marked `needs_human_review`.

### 14.5 Response Planner Agent
- **Responsibilities:** Produce a prioritized, actionable mitigation/response plan (containment, eradication, recovery, and preventive recommendations), aligned to the identified MITRE techniques.
- **Inputs:** `InvestigationSummary`, `IntelligenceContext`.
- **Outputs:** `ResponsePlan` (ranked list of actions, each with rationale, urgency, and MITRE/CISA reference).
- **Internal Workflow:** (1) Map each identified technique to standard mitigations (from MITRE ATT&CK mitigation data) → (2) Prompt LLM to prioritize and phrase actions in operator-friendly language → (3) Rank by urgency/impact → (4) Attach references.
- **Failure Handling:** If no clear technique mapping exists, falls back to a generic incident-response checklist (isolate, preserve evidence, escalate) and flags the plan as "generic — manual review recommended."

### 14.6 Report Generator Agent
- **Responsibilities:** Compile all prior state into a polished, professional incident report (Markdown → PDF), suitable for SOC/compliance consumption.
- **Inputs:** `EvidenceBundle`, `DetectionAssessment`, `IntelligenceContext`, `InvestigationSummary`, `ResponsePlan`.
- **Outputs:** `IncidentReport` (rendered document + structured metadata stored in PostgreSQL).
- **Internal Workflow:** (1) Populate a fixed report template (Executive Summary, Timeline, Technical Details, MITRE Mapping, Mitigation Plan, Appendix/Citations) → (2) Render Markdown → (3) Convert to PDF → (4) Persist report + metadata → (5) Mark Incident as `investigated`.
- **Failure Handling:** If PDF rendering fails, the Markdown report is still persisted and served; the incident is not blocked on PDF conversion success.

---

## 15. LangGraph Workflow Design

The workflow is modeled as a **directed graph with conditional edges**, using a shared `AgentState` (TypedDict/Pydantic model) that accumulates fields as it passes through nodes.

```mermaid
stateDiagram-v2
    [*] --> LogCollector
    LogCollector --> ThreatDetection
    ThreatDetection --> MonitorOnly: confidence < threshold
    ThreatDetection --> ThreatIntelligence: confidence >= threshold
    MonitorOnly --> [*]
    ThreatIntelligence --> Investigation
    Investigation --> NeedsHumanReview: validation failed
    Investigation --> ResponsePlanner: validation passed
    NeedsHumanReview --> ResponsePlanner: analyst approves
    ResponsePlanner --> ReportGenerator
    ReportGenerator --> [*]
```

**Design principles:**
- **Checkpointing:** LangGraph's checkpointer persists state after each node so a failed run can resume rather than restart.
- **Conditional routing:** low-confidence detections short-circuit to `MonitorOnly` to avoid wasting inference on noise.
- **Human-in-the-loop gate:** `NeedsHumanReview` is a soft interrupt — the graph pauses and awaits analyst approval via API before continuing to Response Planner.
- **Idempotency:** Each node is designed so re-running it with the same input state produces an equivalent output (important for the "re-investigate" feature).

---

## 16. Complete Data Flow Diagram

```mermaid
flowchart LR
    L[Raw Log Sources] --> N[Normalizer]
    N --> OSI[(OpenSearch Index)]
    N --> DE[Detection Engine\nSigma + IsolationForest]
    DE -->|trigger event| ORCH[LangGraph Orchestrator]
    ORCH -->|query window| OSI
    ORCH -->|retrieve context| VDB[(ChromaDB)]
    ORCH -->|inference calls| LLM[Ollama / Llama 3.2 3B]
    ORCH -->|persist incident, report| PG[(PostgreSQL)]
    PG --> API[FastAPI REST Layer]
    OSI --> API
    API --> UI[React Dashboard]
    UI -->|analyst actions| API
    API -->|re-run / approve| ORCH
```

---

## 17. API Design

Base path: `/api/v1`. All endpoints (except `/auth/login`) require `Authorization: Bearer <JWT>`.

### 17.1 Authentication

**POST `/auth/login`**
- Request: `{ "username": "string", "password": "string" }`
- Response `200`: `{ "access_token": "string", "token_type": "bearer", "role": "admin|analyst|viewer" }`
- Response `401`: `{ "detail": "Invalid credentials" }`

**POST `/auth/refresh`**
- Request: `{ "refresh_token": "string" }`
- Response `200`: `{ "access_token": "string" }`
- Response `401`: `{ "detail": "Invalid or expired refresh token" }`

### 17.2 Log Ingestion

**POST `/logs/ingest`**
- Request: `{ "source": "string", "format": "json|csv|syslog", "entries": [ ... ] }`
- Response `202`: `{ "ingested_count": 120, "batch_id": "uuid" }`
- Response `400`: `{ "detail": "Schema validation failed", "errors": [ ... ] }`

### 17.3 Incidents

**GET `/incidents`**
- Query params: `status`, `severity`, `from`, `to`, `page`, `page_size`
- Response `200`: `{ "items": [ IncidentSummary ], "total": 42, "page": 1 }`

**GET `/incidents/{incident_id}`**
- Response `200`: `IncidentDetail` (evidence, assessment, intelligence, investigation, response plan, report link)
- Response `404`: `{ "detail": "Incident not found" }`

**POST `/incidents/{incident_id}/reinvestigate`**
- Response `202`: `{ "run_id": "uuid", "status": "queued" }`
- Response `409`: `{ "detail": "Investigation already in progress" }`

**POST `/incidents/{incident_id}/approve`** *(human-in-the-loop gate)*
- Request: `{ "decision": "approve|reject", "note": "string" }`
- Response `200`: `{ "status": "resumed|halted" }`

### 17.4 Reports

**GET `/reports/{incident_id}`**
- Response `200`: `{ "markdown_url": "string", "pdf_url": "string", "generated_at": "iso8601" }`
- Response `404`: `{ "detail": "Report not found" }`

### 17.5 Knowledge Base (admin)

**POST `/knowledge/reindex`**
- Request: `{ "sources": ["mitre", "sigma", "cisa", "nvd"] }`
- Response `202`: `{ "job_id": "uuid" }`
- Response `403`: `{ "detail": "Insufficient role" }`

### 17.6 Users & RBAC (admin)

**GET `/users`** → `200`: `[ UserSummary ]`
**POST `/users`** → `201`: `UserSummary` / `409`: `{ "detail": "Username exists" }`
**PATCH `/users/{id}/role`** → `200`: `{ "id": "uuid", "role": "analyst" }` / `403` / `404`

### 17.7 Audit Logs (admin/auditor)

**GET `/audit-logs`**
- Query params: `actor`, `action`, `from`, `to`, `page`
- Response `200`: `{ "items": [ AuditLogEntry ], "total": int }`

---

## 18. PostgreSQL Database Design

### 18.1 ER Diagram (Mermaid)

```mermaid
erDiagram
    USERS ||--o{ AUDIT_LOGS : "performs"
    USERS ||--o{ INCIDENT_ACTIONS : "acts on"
    INCIDENTS ||--o{ INCIDENT_ACTIONS : "has"
    INCIDENTS ||--|| INVESTIGATIONS : "has"
    INCIDENTS ||--|| RESPONSE_PLANS : "has"
    INCIDENTS ||--|| REPORTS : "has"
    INCIDENTS ||--o{ EVIDENCE_ITEMS : "contains"
    INCIDENTS ||--o{ AGENT_RUNS : "processed by"
    ROLES ||--o{ USERS : "assigned to"

    USERS {
        uuid id PK
        string username
        string password_hash
        uuid role_id FK
        timestamp created_at
        boolean is_active
    }

    ROLES {
        uuid id PK
        string name
        jsonb permissions
    }

    INCIDENTS {
        uuid id PK
        string title
        string severity
        string status
        string detection_source
        timestamp detected_at
        timestamp created_at
    }

    EVIDENCE_ITEMS {
        uuid id PK
        uuid incident_id FK
        string source_type
        jsonb raw_payload
        timestamp event_time
    }

    AGENT_RUNS {
        uuid id PK
        uuid incident_id FK
        string agent_name
        string status
        jsonb output
        timestamp started_at
        timestamp completed_at
    }

    INVESTIGATIONS {
        uuid id PK
        uuid incident_id FK
        text narrative
        jsonb mitre_techniques
        string confidence_level
        timestamp created_at
    }

    RESPONSE_PLANS {
        uuid id PK
        uuid incident_id FK
        jsonb actions
        string status
        timestamp created_at
    }

    REPORTS {
        uuid id PK
        uuid incident_id FK
        string markdown_path
        string pdf_path
        timestamp generated_at
    }

    INCIDENT_ACTIONS {
        uuid id PK
        uuid incident_id FK
        uuid user_id FK
        string action_type
        text note
        timestamp created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid user_id FK
        string action
        jsonb metadata
        timestamp created_at
    }
```

### 18.2 Table Notes

| Table | Purpose | PK | Notable FKs |
|---|---|---|---|
| `roles` | Defines RBAC roles and permission sets | `id` | — |
| `users` | Platform users | `id` | `role_id → roles.id` |
| `incidents` | Core incident record | `id` | — |
| `evidence_items` | Raw/normalized evidence tied to an incident | `id` | `incident_id → incidents.id` |
| `agent_runs` | Per-agent execution trace (for observability/debugging) | `id` | `incident_id → incidents.id` |
| `investigations` | Investigation Agent's output | `id` | `incident_id → incidents.id` |
| `response_plans` | Response Planner Agent's output | `id` | `incident_id → incidents.id` |
| `reports` | Generated report file references | `id` | `incident_id → incidents.id` |
| `incident_actions` | Human actions taken (approve/reject/reinvestigate) | `id` | `incident_id`, `user_id` |
| `audit_logs` | Immutable, append-only audit trail | `id` | `user_id → users.id` |

`audit_logs` has no UPDATE/DELETE grants at the DB role level — insert-only, enforced by database permissions, not just application logic.

---

## 19. OpenSearch Index Design

| Index | Purpose | Key Fields |
|---|---|---|
| `sentinelai-logs-raw-*` (daily rollover) | Stores raw ingested log entries as received | `@timestamp`, `source`, `raw_message`, `batch_id` |
| `sentinelai-logs-normalized-*` (daily rollover) | Stores normalized event schema used by detection engine | `@timestamp`, `event_type`, `src_ip`, `dst_ip`, `user`, `process`, `host`, `severity_hint` |
| `sentinelai-detections` | Stores Sigma/IsolationForest detection trigger events | `detection_id`, `rule_id`, `anomaly_score`, `matched_fields`, `incident_id` |

**Design notes:**
- Daily index rollover with an Index State Management (ISM) policy: hot for 7 days → warm for 23 days → delete after 30 days (configurable), to bound local disk usage.
- `normalized` index uses explicit mappings (not dynamic) for the common event schema to keep detection queries predictable.
- `incident_id` is written back into `sentinelai-detections` once an incident is created, enabling the Log Collector Agent to query all related raw/normalized events by time-window and correlated fields.

---

## 20. ChromaDB Knowledge Collection Design

| Collection | Source | Chunking Strategy | Metadata Fields |
|---|---|---|---|
| `mitre_attack` | MITRE ATT&CK STIX/JSON corpus | Per-technique + per-sub-technique | `technique_id`, `tactic`, `platform` |
| `sigma_rules` | Sigma Rules repository | Per-rule (title + detection logic + description) | `rule_id`, `log_source`, `severity`, `tags` |
| `cisa_advisories` | CISA advisory bulletins | Per-advisory, split by section | `advisory_id`, `published_date`, `vendor` |
| `nvd_cve` | NVD CVE JSON feed | Per-CVE record | `cve_id`, `cvss_score`, `cwe_id`, `published_date` |

Each collection uses a local embedding model (served via Ollama, e.g., a lightweight embedding-capable model) so embedding generation stays fully local and free. Collections are refreshed via the `/knowledge/reindex` admin endpoint, which re-pulls source data (from locally cached/downloaded snapshots) and re-embeds changed records only (hash-based change detection).

---

## 21. RAG Pipeline Architecture

```mermaid
flowchart TB
    Q["Query: keywords from\nDetectionAssessment"] --> EMB["Local Embedding Model\n(via Ollama)"]
    EMB --> RET["Similarity Search\nacross 4 ChromaDB collections"]
    RET --> FUSE["Result Fusion & Re-ranking\n(recency + relevance score)"]
    FUSE --> CTX["Context Assembly\nwith source citations"]
    CTX --> PROMPT["Grounded Prompt Construction"]
    PROMPT --> LLM["Llama 3.2 (3B) via Ollama"]
    LLM --> OUT["IntelligenceContext /\nInvestigationSummary"]
```

**Grounding rule (enforced in prompt design):** the LLM is explicitly instructed to only assert facts present in the retrieved context, and to output "insufficient information" rather than fabricate a MITRE technique ID or CVE that wasn't retrieved. Every factual claim in downstream outputs carries a `source_ref` back to the originating ChromaDB collection + document ID.

---

## 22. Security Architecture

### 22.1 Authentication
- JWT-based, issued on `/auth/login`, short-lived access token (15 min) + refresh token (7 days).
- Passwords hashed with bcrypt/argon2 (via `passlib`); never stored or logged in plaintext.

### 22.2 Authorization (RBAC)
| Role | Permissions |
|---|---|
| **Admin** | Full access: user management, knowledge reindex, audit logs, all incident operations |
| **Analyst** | View/investigate incidents, approve human-in-the-loop gates, download reports |
| **Viewer** | Read-only access to incidents and reports |

RBAC enforced via FastAPI dependency-injected permission checks on every route, backed by the `roles.permissions` JSONB policy map.

### 22.3 JWT Handling
- Signed with a locally-managed secret (HS256) or asymmetric keys (RS256) stored in environment/secret store, never committed to source control.
- Tokens carry `sub` (user id), `role`, `iat`, `exp`; validated on every request via middleware.

### 22.4 Audit Logs
- Every authentication event, RBAC-denied attempt, incident action, and admin operation is appended to `audit_logs`.
- Table is insert-only at the database permission level (no UPDATE/DELETE grants for the application DB role) to preserve integrity.

### 22.5 Additional Controls
- Rate limiting on `/auth/login` to reduce brute-force risk.
- Input validation via Pydantic schemas on all endpoints (defense against malformed/oversized ingestion payloads).
- CORS restricted to the known frontend origin(s).
- Secrets (DB credentials, JWT signing key) managed via `.env` / Docker secrets, excluded from version control via `.gitignore`.

---

## 23. Logging Strategy

- **Structured JSON logging** across all services (`timestamp`, `service`, `level`, `correlation_id`, `message`, `context`).
- **Correlation ID** generated at ingestion/API entry and propagated through the entire LangGraph run so every agent's log lines for a given incident can be traced end-to-end.
- **Log levels:** `DEBUG` (dev only), `INFO` (normal operation, agent transitions), `WARNING` (degraded mode, e.g., RAG source unavailable), `ERROR` (node failure), `CRITICAL` (service-level outage).
- Agent-level logs additionally recorded to the `agent_runs` table for structured querying from the dashboard (separate from free-text application logs).
- Local log aggregation via OpenSearch (a dedicated `sentinelai-app-logs-*` index) for searchability, avoiding any external log SaaS.

---

## 24. Error Handling Strategy

| Layer | Strategy |
|---|---|
| API Layer | Global exception handler returns consistent `{ "detail": ..., "error_code": ... }` envelope; no stack traces leaked to clients |
| Detection Engine | Rule evaluation errors isolated per-rule (one bad Sigma rule doesn't halt the batch); logged and skipped |
| Orchestrator (LangGraph) | Per-node try/except with defined fallback behavior (see Section 14 per-agent failure handling); state marked `partial`/`failed` rather than crashing the run |
| Inference Layer | Timeout + retry (max 2 retries, exponential backoff) on Ollama calls; circuit breaker opens after repeated failures, surfacing a clear "AI inference unavailable" status rather than hanging |
| Knowledge Layer | Missing/unavailable collections degrade gracefully; retrieval failures never block the pipeline, only reduce context richness (explicitly flagged) |
| Persistence Layer | DB transaction wrapping for multi-table writes (e.g., incident + evidence); on failure, rollback and surface a retryable `500` |
| Frontend | Central API error interceptor with user-friendly toast messages; distinguishes `4xx` (actionable) from `5xx` (retry/contact admin) |

---

## 25. Folder Structure

### 25.1 Backend

```
sentinelai-backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── logging.py
│   │   └── exceptions.py
│   ├── api/
│   │   └── v1/
│   │       ├── routers/
│   │       │   ├── auth.py
│   │       │   ├── logs.py
│   │       │   ├── incidents.py
│   │       │   ├── reports.py
│   │       │   ├── knowledge.py
│   │       │   ├── users.py
│   │       │   └── audit.py
│   │       └── deps.py
│   ├── models/            # SQLAlchemy ORM models
│   ├── schemas/           # Pydantic request/response schemas
│   ├── services/
│   │   ├── ingestion/
│   │   ├── detection/
│   │   │   ├── sigma_engine/
│   │   │   └── isolation_forest/
│   │   ├── knowledge/     # ChromaDB collection management
│   │   ├── rag/
│   │   ├── reports/
│   │   └── audit/
│   ├── agents/
│   │   ├── base_agent.py
│   │   ├── log_collector_agent.py
│   │   ├── threat_detection_agent.py
│   │   ├── threat_intelligence_agent.py
│   │   ├── investigation_agent.py
│   │   ├── response_planner_agent.py
│   │   └── report_generator_agent.py
│   ├── graph/
│   │   ├── state.py       # AgentState definition
│   │   ├── workflow.py    # LangGraph graph construction
│   │   └── checkpointer.py
│   ├── db/
│   │   ├── session.py
│   │   └── migrations/    # Alembic
│   └── search/
│       └── opensearch_client.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── scripts/
│   ├── seed_knowledge_base.py
│   └── generate_sample_logs.py
├── docker/
│   └── Dockerfile
├── requirements.txt
├── alembic.ini
└── pyproject.toml
```

### 25.2 Frontend

```
sentinelai-frontend/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── api/
│   │   ├── client.ts
│   │   ├── auth.api.ts
│   │   ├── incidents.api.ts
│   │   └── reports.api.ts
│   ├── components/
│   │   ├── common/
│   │   ├── incidents/
│   │   │   ├── IncidentQueue.tsx
│   │   │   ├── IncidentDetail.tsx
│   │   │   └── AgentTraceViewer.tsx
│   │   ├── reports/
│   │   └── auth/
│   ├── pages/
│   │   ├── LoginPage.tsx
│   │   ├── DashboardPage.tsx
│   │   ├── IncidentDetailPage.tsx
│   │   ├── ReportsPage.tsx
│   │   ├── UsersPage.tsx
│   │   └── AuditLogPage.tsx
│   ├── hooks/
│   ├── store/            # state management (e.g., Zustand/Redux)
│   ├── types/
│   ├── utils/
│   └── styles/
│       └── tailwind.css
├── public/
├── tests/
├── docker/
│   └── Dockerfile
├── tailwind.config.ts
├── tsconfig.json
└── package.json
```

---

## 26. Coding Standards

**Python (Backend)**
- PEP 8 compliant; enforced via `ruff`/`flake8` + `black` formatting.
- Type hints mandatory on all function signatures; `mypy` in CI.
- Pydantic models for all I/O boundaries — no raw dict payloads across layer boundaries.
- One class/responsibility per file for agents and services; no god-modules.
- Docstrings (Google style) on every public function/class.

**TypeScript (Frontend)**
- Strict mode enabled in `tsconfig.json`.
- ESLint + Prettier enforced.
- Functional components + hooks only; no class components.
- Co-located component styles via Tailwind utility classes; no inline style objects except for computed dynamic values.
- API layer fully typed (no `any`); shared types generated/mirrored from backend Pydantic schemas where feasible.

**General**
- Conventional Commits for commit messages (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).
- No secrets, credentials, or API keys in source; `.env.example` provided, real `.env` gitignored.
- Every new agent/service ships with unit tests before merge.

---

## 27. Git Branch Strategy

**Model:** GitFlow-inspired, simplified for a solo/small-team project.

```
main                (production-ready, tagged releases)
 └── develop        (integration branch, always deployable to local/dev env)
      ├── feature/agent-log-collector
      ├── feature/rag-pipeline
      ├── feature/dashboard-incident-queue
      ├── bugfix/sigma-rule-parsing
      ├── release/v1.0.0
      └── hotfix/jwt-refresh-bug
```

**Rules:**
- All feature work branches from `develop`, merges back via PR with at least one self-review checklist pass.
- `release/*` branches used for stabilization before merging into `main` and tagging (`v1.0.0`, `v1.1.0`, ...).
- `hotfix/*` branches from `main` for urgent production fixes, merged into both `main` and `develop`.
- No direct commits to `main` or `develop`.

---

## 28. Sprint Roadmap

| Sprint | Theme | Key Deliverables |
|---|---|---|
| **Sprint 0** | Architecture & Planning | This SAD, requirements, diagrams, standards (no code) |
| **Sprint 1** | Foundations | Repo scaffolding, Docker Compose (Postgres, OpenSearch, ChromaDB, Ollama), Auth (JWT+RBAC), CI skeleton |
| **Sprint 2** | Ingestion & Detection | Log ingestion API, normalizer, Sigma rule engine integration, Isolation Forest baseline model |
| **Sprint 3** | Knowledge Base & RAG | ChromaDB collections built from MITRE/Sigma/CISA/NVD, embedding pipeline, retrieval API |
| **Sprint 4** | Agent Framework | LangGraph `AgentState`, base agent class, Log Collector + Threat Detection agents wired end-to-end |
| **Sprint 5** | Intelligence & Investigation | Threat Intelligence Agent + Investigation Agent, grounding/validation logic |
| **Sprint 6** | Response & Reporting | Response Planner Agent, Report Generator Agent, Markdown→PDF rendering |
| **Sprint 7** | API Completion | Full REST surface (incidents, reports, users, audit), error handling, rate limiting |
| **Sprint 8** | Dashboard v1 | React dashboard: login, incident queue, incident detail, agent trace viewer |
| **Sprint 9** | Dashboard v2 & Reports UI | Report viewer/download, analytics view, audit log viewer, RBAC-aware UI |
| **Sprint 10** | Hardening | Security review, logging/observability polish, load testing on local hardware |
| **Sprint 11** | Documentation & Demo | Final README, architecture diagrams refresh, demo script, recorded walkthrough |
| **Sprint 12** | Stabilization / v1.0 Release | Bug fixes, `release/v1.0.0` branch, tag and freeze |

---

## 29. Risks and Mitigation

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| Local LLM (3B model) produces inconsistent/low-quality reasoning | High | Medium | Strong grounding via RAG, structured prompts, validation step in Investigation Agent, human-in-the-loop gate |
| Hallucinated MITRE/CVE references | High | Medium | Enforce "cite-or-abstain" prompting; post-generation reference validation against retrieved context |
| Local hardware resource constraints (CPU-only inference latency) | Medium | High | Use small model (3B), cap context size, async/queued processing, set realistic NFR (≤90s/incident) |
| Sigma rule false positives/negatives | Medium | Medium | Combine with Isolation Forest signal; tune confidence threshold before triggering full agent workflow |
| Data drift in Isolation Forest model | Medium | Medium | Periodic retraining script; document retraining cadence in future enhancements |
| Knowledge base staleness (CVE/CISA feeds) | Medium | Medium | `/knowledge/reindex` endpoint + documented manual refresh cadence |
| Scope creep (active response, YARA, etc.) | Medium | Medium | Strict Sprint 0 scope boundaries (Section 5.2); future work tracked separately |
| Single-developer bandwidth (if solo project) | Medium | High | Sprint roadmap paced conservatively; modular architecture allows partial delivery without breaking the whole system |

---

## 30. Future Enhancements

- **YARA integration** for file/malware-artifact scanning as an additional detection source.
- **Active response automation** (auto-isolate host, auto-disable account) gated behind explicit analyst approval workflows.
- **Multi-model ensemble** (larger local models via Ollama for higher-severity incidents, small model for triage).
- **Threat-hunting query builder** in the dashboard for proactive (non-alert-driven) investigation.
- **Multi-tenancy** support for MSSP-style deployments.
- **Fine-tuned/distilled local model** trained specifically on SOC report style and MITRE terminology.
- **Real-time streaming ingestion** (Kafka/Redpanda) replacing batch/file-based ingestion.
- **Feedback loop:** analyst corrections fed back to improve Isolation Forest thresholds and prompt templates.

---

## 31. Deployment Architecture

Fully containerized, local-first deployment via **Docker Compose** — no cloud dependency required.

```mermaid
flowchart TB
    subgraph Host["Local Host Machine / On-Prem Server"]
        subgraph Compose["Docker Compose Network"]
            FE["frontend\n(React build served via Nginx)"]
            BE["backend\n(FastAPI + Uvicorn)"]
            OLL["ollama\n(Llama 3.2 3B)"]
            PGC["postgres"]
            OSC["opensearch"]
            CDB["chromadb"]
        end
    end
    Analyst((Analyst Browser)) --> FE
    FE --> BE
    BE --> OLL
    BE --> PGC
    BE --> OSC
    BE --> CDB
```

- Single `docker-compose.yml` orchestrates all services with named volumes for `postgres`, `opensearch`, `chromadb`, and `ollama` model cache — ensuring persistence across restarts.
- Environment-specific config via `.env` files (`.env.dev`, `.env.local`), never committed.
- No external network egress required after initial one-time pulls (Docker images, Ollama model weights, knowledge base source snapshots).
- Optional reverse proxy (Nginx/Traefik) in front of `frontend`/`backend` for TLS termination in on-prem deployments.

---

## 32. Sequence Diagrams (Mermaid)

### 32.1 End-to-End Incident Lifecycle

```mermaid
sequenceDiagram
    participant Log as Log Source
    participant Ing as Ingestion Service
    participant Det as Detection Engine
    participant Orc as LangGraph Orchestrator
    participant Rag as RAG/ChromaDB
    participant Llm as Ollama (Llama 3.2 3B)
    participant DB as PostgreSQL
    participant UI as Dashboard

    Log->>Ing: Send raw log batch
    Ing->>Det: Normalized events
    Det->>Det: Sigma match + Isolation Forest score
    Det->>Orc: Trigger event (incident candidate)
    Orc->>DB: Create Incident (status=detected)
    Orc->>Orc: Log Collector Agent gathers evidence
    Orc->>Llm: Threat Detection Agent reasoning
    Orc->>Rag: Threat Intelligence Agent retrieval
    Rag-->>Orc: MITRE/CVE/Sigma/CISA context
    Orc->>Llm: Investigation Agent synthesis
    Orc->>Llm: Response Planner Agent
    Orc->>Llm: Report Generator Agent
    Orc->>DB: Persist investigation, plan, report
    Orc->>DB: Update Incident (status=investigated)
    UI->>DB: Fetch incident detail
    DB-->>UI: Incident + report
```

### 32.2 Human-in-the-Loop Approval

```mermaid
sequenceDiagram
    participant Orc as Orchestrator
    participant DB as PostgreSQL
    participant Analyst
    participant API as FastAPI

    Orc->>DB: Investigation flagged needs_human_review
    Analyst->>API: GET /incidents/{id}
    API-->>Analyst: Investigation summary (low confidence)
    Analyst->>API: POST /incidents/{id}/approve {decision: approve}
    API->>DB: Record approval (incident_actions, audit_logs)
    API->>Orc: Resume graph execution
    Orc->>Orc: Continue to Response Planner Agent
```

---

## 33. Class Diagrams (PlantUML)

```plantuml
@startuml
abstract class BaseAgent {
  +name: str
  +run(state: AgentState): AgentState
  #call_llm(prompt: str): str
  #handle_failure(error: Exception): AgentState
}

class LogCollectorAgent extends BaseAgent
class ThreatDetectionAgent extends BaseAgent
class ThreatIntelligenceAgent extends BaseAgent
class InvestigationAgent extends BaseAgent
class ResponsePlannerAgent extends BaseAgent
class ReportGeneratorAgent extends BaseAgent

class AgentState {
  +incident_id: UUID
  +evidence_bundle: EvidenceBundle
  +detection_assessment: DetectionAssessment
  +intelligence_context: IntelligenceContext
  +investigation_summary: InvestigationSummary
  +response_plan: ResponsePlan
  +status: str
}

class EvidenceBundle {
  +raw_logs: list
  +normalized_logs: list
  +time_window: tuple
}

class DetectionAssessment {
  +classification: str
  +confidence: float
  +severity: str
  +candidate_categories: list
}

class IntelligenceContext {
  +mitre_techniques: list
  +cves: list
  +advisories: list
  +citations: list
}

class InvestigationSummary {
  +narrative: str
  +timeline: list
  +affected_assets: list
  +confidence_level: str
}

class ResponsePlan {
  +actions: list
  +status: str
}

class WorkflowOrchestrator {
  +graph: StateGraph
  +run(incident_id: UUID): AgentState
  +resume(incident_id: UUID): AgentState
}

WorkflowOrchestrator --> AgentState
BaseAgent --> AgentState
AgentState --> EvidenceBundle
AgentState --> DetectionAssessment
AgentState --> IntelligenceContext
AgentState --> InvestigationSummary
AgentState --> ResponsePlan
@enduml
```

---

## 34. State Diagrams

### 34.1 Incident Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Detected
    Detected --> Investigating: LangGraph run started
    Investigating --> MonitorOnly: low confidence
    Investigating --> NeedsHumanReview: validation failed
    NeedsHumanReview --> Investigating: analyst approves
    NeedsHumanReview --> Closed: analyst rejects (false positive)
    Investigating --> Investigated: workflow completed
    Investigated --> Reopened: analyst triggers reinvestigation
    Reopened --> Investigating
    Investigated --> Closed: analyst closes incident
    MonitorOnly --> Closed
    Closed --> [*]
```

### 34.2 Agent Run State Machine

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> Running
    Running --> Success
    Running --> PartialSuccess: degraded/fallback path used
    Running --> Failed: unrecoverable error
    Success --> [*]
    PartialSuccess --> [*]
    Failed --> [*]
```

---

## 35. README Structure

Recommended top-level `README.md` outline for the repository:

```
# SentinelAI

## Overview
Short description, badges (build status, license, tech stack)

## Key Features
Bullet list mapped to Section 4 objectives

## Architecture
Link to this SAD (docs/architecture/SentinelAI_Sprint0_SAD.md) + embedded high-level diagram

## Tech Stack
Table mirroring the stack in this document

## Getting Started
- Prerequisites (Docker, Docker Compose, ~16GB RAM)
- Clone & configure .env
- `docker compose up --build`
- Seed knowledge base: `scripts/seed_knowledge_base.py`
- Access dashboard at localhost:<port>

## Project Structure
Link to Section 25 folder structures

## API Documentation
Link to FastAPI auto-generated `/docs` (Swagger) + Section 17 summary

## Running Tests
Backend: `pytest`; Frontend: `npm test`

## Sprint Roadmap
Link to Section 28

## Contributing
Branching strategy (Section 27), coding standards (Section 26)

## License
```

---

## 36. Final Development Checklist

**Architecture & Planning (Sprint 0 — this document)**
- [x] Executive summary, problem/vision statements defined
- [x] Functional & non-functional requirements documented
- [x] User stories captured per persona
- [x] Use case, architecture, sequence, class, and state diagrams produced
- [x] Agent responsibilities, I/O contracts, and failure handling defined
- [x] LangGraph workflow topology defined
- [x] API contract (endpoints, requests, responses, status codes) defined
- [x] Database schema (PostgreSQL) and search/index design (OpenSearch) defined
- [x] RAG/knowledge base design (ChromaDB collections) defined
- [x] Security architecture (JWT, RBAC, audit logging) defined
- [x] Logging & error-handling strategy defined
- [x] Folder structures (frontend/backend) defined
- [x] Coding standards and Git branching strategy defined
- [x] Sprint roadmap (Sprints 1–12) defined
- [x] Risks identified with mitigations
- [x] Deployment architecture (Docker Compose, fully local) defined
- [x] README structure defined

**Before Sprint 1 kickoff, confirm:**
- [ ] Local hardware meets minimum spec (CPU-only, ≥16GB RAM recommended)
- [ ] Ollama installed locally and Llama 3.2 (3B) pulled successfully
- [ ] Docker & Docker Compose installed and verified
- [ ] MITRE ATT&CK, Sigma Rules, CISA Advisories, NVD CVE datasets identified and download strategy confirmed (one-time local snapshot, no paid feed)
- [ ] Repository initialized with `main`/`develop` branches and this SAD committed under `docs/architecture/`

---

*End of Sprint 0 Software Architecture Document — SentinelAI v1.0 Draft*
