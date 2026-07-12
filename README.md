# SentinelAI

**Autonomous Multi-Agent Cybersecurity Threat Detection and Response Platform**

> **Sprint 1** — Project Foundation (backend, frontend, database, Docker, auth).
> **Sprint 2** — Log Ingestion & OpenSearch Integration: upload CSV/JSON log
> files, normalize them into a common schema, index them into OpenSearch,
> and search/browse them from the dashboard.
>
> Still not implemented: AI agents, LangGraph, RAG, or automated threat
> detection (Sigma rules / anomaly detection) — those are Sprint 3+.
> See `docs/architecture/SentinelAI_Sprint0_SAD.md` for the full architecture
> and sprint roadmap.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Tailwind CSS, React Router, Axios, TanStack Query |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2.0, Alembic |
| Log Storage & Search | OpenSearch (4 indices: system, security, application, network) |
| Relational Storage | PostgreSQL (users, incidents, reports, audit logs, upload metadata) |
| AI (future sprints) | LangGraph, LangChain, Ollama, Llama 3.2 (3B) |
| Knowledge (future sprints) | ChromaDB, MITRE ATT&CK, Sigma Rules, NVD, CISA |

Everything runs **100% locally** with **no paid APIs**.

---

## What Sprint 2 Added

- **Log ingestion**: `POST /logs/upload` accepts CSV or JSON/NDJSON files
- **Normalization**: arbitrary source field names (`src_ip`, `srcip`,
  `source_address`, ...) are mapped onto one common schema before indexing
- **Search & browse**: full-text search, filtering by index/severity,
  pagination, and a log detail view, all backed by OpenSearch
- **Statistics**: aggregate counts by severity and by day
- **Frontend pages**: Upload Logs, Log Explorer, Search Logs — all wired
  to the live API via TanStack Query
- **Testing**: unit tests (parsers, normalizer, service logic) plus real
  integration tests against a live Postgres + OpenSearch (`pytest -m integration`)

---

## Folder Structure

```
SentinelAI/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI application factory
│   │   ├── api/v1/                 # Versioned API routes (health, auth, logs)
│   │   ├── core/                   # Security (JWT, password hashing)
│   │   ├── config/                 # Pydantic settings (dev/test/prod)
│   │   ├── middleware/             # Request logging middleware
│   │   ├── dependencies/           # FastAPI DI providers
│   │   ├── database/               # SQLAlchemy engine/session/base
│   │   ├── search/                 # OpenSearch client, index definitions, init
│   │   ├── models/                 # ORM models (users, incidents, reports, audit_logs, log_uploads)
│   │   ├── schemas/                # Pydantic request/response schemas
│   │   ├── services/                # Business logic layer
│   │   │   └── parsers/             # CSV/JSON log parsers (Strategy pattern)
│   │   ├── repositories/           # Data access layer (Repository Pattern)
│   │   ├── utils/
│   │   ├── logging/                 # Structured console/file logging
│   │   ├── exceptions/              # Custom exceptions + global handlers
│   │   └── tests/                   # Pytest suite
│   │       └── integration/         # Tests requiring real Postgres/OpenSearch
│   ├── alembic/                     # DB migrations
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/                     # Axios client + endpoint functions (auth, system, logs)
│   │   ├── components/
│   │   │   └── logs/                # Upload dropzone, log table, detail drawer, filters, etc.
│   │   ├── layouts/                  # DashboardLayout
│   │   ├── pages/                    # Login, Dashboard, Upload Logs, Log Explorer, Search, placeholders
│   │   ├── routes/                   # AppRouter, ProtectedRoute
│   │   └── types/
│   ├── package.json
│   ├── .env.example
│   └── Dockerfile
├── docs/
│   └── architecture/                 # Sprint 0 Software Architecture Document
└── docker-compose.yml
```

---

## Prerequisites

- Python 3.12+
- Node.js 20+
- Docker & Docker Compose
- ~16GB RAM recommended (for later sprints running Ollama + Llama 3.2 3B)

---

## Installation

### 1. Clone and configure environment files

```bash
git clone https://github.com/<your-username>/SentinelAI.git
cd SentinelAI

cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Edit `backend/.env` and change `SECRET_KEY` and the mock admin credentials
for anything beyond local development.

### 2. Backend — install dependencies

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

This includes `opensearch-py` (OpenSearch client) and `python-dateutil`
(flexible timestamp parsing for log normalization), added in Sprint 2.

### 3. Frontend — install dependencies

```bash
cd frontend
npm install
```

---

## Running Locally (without Docker)

**Start PostgreSQL and OpenSearch** (via Docker is easiest even in local-run mode):

```bash
docker compose up -d postgres opensearch
```

OpenSearch takes noticeably longer to start than Postgres (20-30 seconds
typical). Check both are healthy before continuing:

```bash
docker compose ps
```

> **Note on `OPENSEARCH_INITIAL_ADMIN_PASSWORD`:** OpenSearch 2.12+
> requires this environment variable to be set even when the security
> plugin is disabled for local dev, or the container will crash-loop on
> startup. It's already set in `docker-compose.yml` — no action needed
> unless you're editing that file.

**Run database migrations:**

```bash
cd backend
alembic upgrade head
```

**Run the backend:**

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

On startup, the backend automatically creates the four OpenSearch log
indices if they don't already exist (`sentinelai-system_logs`,
`sentinelai-security_logs`, `sentinelai-application_logs`,
`sentinelai-network_logs`). This is safe to run repeatedly — existing
indices are left untouched.

- API root: http://localhost:8000/api/v1
- Swagger docs: http://localhost:8000/docs
- Health check: http://localhost:8000/api/v1/health — now also reports
  OpenSearch connectivity (`"opensearch": "connected"`)

**Run the frontend:**

```bash
cd frontend
npm install
npm run build   # first time: verifies the TypeScript compiles cleanly
npm run dev
```

- App: http://localhost:5173
- Default mock login: `admin` / `changeme` (Sprint 1 only — no registration flow yet)

---

## Running with Docker Compose (full stack)

```bash
docker compose up --build
```

This starts: `backend`, `frontend`, `postgres`, `opensearch`, `chromadb`, `ollama`.

Once containers are healthy, run migrations inside the backend container:

```bash
docker compose exec backend alembic upgrade head
```

Access points:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api/v1
- Swagger: http://localhost:8000/docs
- OpenSearch: http://localhost:9200
- ChromaDB: http://localhost:8000 (internal container port; mapped per compose file)
- Ollama: http://localhost:11434

To stop everything:

```bash
docker compose down
```

To stop and wipe all data volumes (fresh start):

```bash
docker compose down -v
```

---

## Uploading Log Files

### Via the dashboard

1. Log in at http://localhost:5173
2. Click **Upload Logs** in the sidebar
3. Choose a target index (Security Logs, System Logs, Application Logs, or Network Logs)
4. Drag & drop a CSV or JSON file, or click to browse
5. Check **Log Explorer** to see the parsed, normalized entries

### Via the API directly

**Get a token:**
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"changeme"}'
```

**Upload a file** (example CSV content):
```csv
user,action,src_ip
alice,login,192.168.1.10
bob,logout,192.168.1.15
```
```bash
curl -X POST http://localhost:8000/api/v1/logs/upload \
  -H "Authorization: Bearer <access_token>" \
  -F "file=@test.csv" \
  -F "index_type=security_logs"
```

**Search what you just uploaded:**
```bash
curl "http://localhost:8000/api/v1/logs/search?q=login" \
  -H "Authorization: Bearer <access_token>"
```

### Supported formats

| Format | Notes |
|---|---|
| CSV | First row must be a header; BOM-prefixed files (common from Excel) are handled automatically |
| JSON | Either a single JSON array `[{...}, {...}]`, or newline-delimited JSON (one object per line) |

### Field mapping

Uploaded files don't need to match an exact schema — common aliases are
recognized automatically (case-insensitive):

| Canonical field | Recognized aliases |
|---|---|
| `timestamp` | `timestamp`, `time`, `datetime`, `date`, `@timestamp`, `event_time` |
| `source_ip` | `source_ip`, `src_ip`, `srcip`, `source_address`, `client_ip`, `ip_src` |
| `destination_ip` | `destination_ip`, `dst_ip`, `dstip`, `dest_ip`, `ip_dst` |
| `username` | `username`, `user`, `user_name`, `account`, `actor`, `login` |
| `hostname` | `hostname`, `host`, `host_name`, `computer`, `device_name` |
| `severity` | `severity`, `level`, `log_level`, `priority` (also normalizes syslog numeric levels and synonyms like `warn` → `warning`) |

Any fields that don't match a known alias are preserved (not discarded)
inside the `raw_log` field of the indexed document.

---

## API Reference (Sprint 1 + 2)

Full interactive docs are always available at `/docs` (Swagger) once the
backend is running. Summary of the current endpoint surface:

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| POST | `/api/v1/auth/login` | Log in, receive JWT access/refresh tokens | — |
| GET | `/api/v1/auth/me` | Return the identity encoded in the current token | Any role |
| GET | `/api/v1/health` | App, database, and OpenSearch connectivity status | — |
| GET | `/api/v1/version` | App name/version/environment | — |
| POST | `/api/v1/logs/upload` | Upload a CSV/JSON log file for parsing + indexing | Any role |
| GET | `/api/v1/logs` | List log entries, paginated, filterable by index/severity | Any role |
| GET | `/api/v1/logs/search` | Full-text search across log entries | Any role |
| GET | `/api/v1/logs/{log_id}` | Get a single log entry by ID | Any role |
| DELETE | `/api/v1/logs/{log_id}` | Delete a single log entry | admin, analyst |
| GET | `/api/v1/logs/statistics` | Aggregate counts by severity and by day | Any role |
| POST | `/api/v1/logs/reindex` | Recreate any missing OpenSearch indices | admin only |

---

## Running Tests

```bash
cd backend
pytest
```

Tests run against `ENVIRONMENT=testing`, which uses a separate database
name (`sentinelai_test`) via `TestingSettings`. Table creation/teardown
for this database is handled automatically by a session-scoped pytest
fixture — no manual migration step needed for tests.

**One-time setup for integration tests:** create the test database if it
doesn't already exist:
```bash
docker exec -it sentinelai-postgres psql -U sentinelai -d sentinelai -c "CREATE DATABASE sentinelai_test;"
```

**Run only fast unit tests** (parsers, normalizer, schemas, mocked services/API — no real DB/OpenSearch required):
```bash
pytest -m "not integration"
```

**Run only integration tests** (real Postgres + real OpenSearch):
```bash
pytest -m integration
```

Integration tests skip gracefully (rather than fail) if OpenSearch isn't
reachable, since it's slower to start than Postgres. If the test
*database* itself isn't reachable at all, the whole session exits
immediately with a clear message rather than a wall of unrelated failures.

---

## Development Workflow

1. Branch from `develop`: `git checkout -b feature/<short-description>`
2. Make changes, keeping within the layer boundaries (routers call
   services, services call repositories — never skip layers).
3. Run `pytest` before committing.
4. Commit using Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`).
5. Open a PR into `develop`.
6. Release branches (`release/vX.Y.Z`) are cut from `develop` and merged
   into `main` when stable.

See `docs/architecture/SentinelAI_Sprint0_SAD.md` for full coding
standards, branching strategy, and the sprint roadmap.

---

## Current Scope Notes (Sprint 1 + 2)

- **No detection logic yet** (Sigma rules / Isolation Forest anomaly
  detection) — this is Sprint 3. Right now, uploaded logs are stored and
  searchable, but nothing automatically flags them as suspicious.
- **No AI agents / LangGraph / RAG** yet — Sprints 4–6.
- **No registration flow** — login only, with a mock-admin fallback
  defined in `backend/.env` (`MOCK_ADMIN_USERNAME` / `MOCK_ADMIN_PASSWORD`).
- **Incidents/Reports/Audit Logs pages are still placeholders** — their
  backing tables exist (Sprint 1 migration) but no business logic writes
  to them yet.
- **Upload history isn't persisted to a dedicated list view** — the
  `log_uploads` table records every upload's outcome, but there's no
  `GET /logs/uploads` endpoint yet; the Upload Logs page only shows the
  current browser session's history.

---

## License

Internal / academic project — license to be finalized before public release.