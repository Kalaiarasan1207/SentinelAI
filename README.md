# SentinelAI

**Autonomous Multi-Agent Cybersecurity Threat Detection and Response Platform**

> Sprint 1 — Project Foundation. This sprint delivers the runnable
> scaffolding (backend, frontend, database, Docker) that later sprints
> (detection, AI agents, RAG, dashboards) will build on. No threat
> detection, AI reasoning, or RAG logic is implemented yet — see
> `docs/architecture/SentinelAI_Sprint0_SAD.md` for the full architecture.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Tailwind CSS, React Router, Axios, TanStack Query |
| Backend | FastAPI, Python 3.12, SQLAlchemy 2.0, Alembic |
| AI (future sprints) | LangGraph, LangChain, Ollama, Llama 3.2 (3B) |
| Knowledge (future sprints) | ChromaDB, MITRE ATT&CK, Sigma Rules, NVD, CISA |
| Storage | PostgreSQL, OpenSearch |

Everything runs **100% locally** with **no paid APIs**.

---

## Folder Structure

```
SentinelAI/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI application factory
│   │   ├── api/v1/                 # Versioned API routes
│   │   ├── core/                   # Security (JWT, password hashing)
│   │   ├── config/                 # Pydantic settings (dev/test/prod)
│   │   ├── middleware/             # Request logging middleware
│   │   ├── dependencies/           # FastAPI DI providers
│   │   ├── database/               # SQLAlchemy engine/session/base
│   │   ├── models/                 # ORM models
│   │   ├── schemas/                # Pydantic request/response schemas
│   │   ├── services/                # Business logic layer
│   │   ├── repositories/           # Data access layer (Repository Pattern)
│   │   ├── utils/
│   │   ├── logging/                 # Structured console/file logging
│   │   ├── exceptions/              # Custom exceptions + global handlers
│   │   └── tests/                   # Pytest suite
│   ├── alembic/                     # DB migrations
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/                     # Axios client + endpoint functions
│   │   ├── components/              # Reusable UI (Sidebar, TopNav, Loading, ErrorState)
│   │   ├── layouts/                  # DashboardLayout
│   │   ├── pages/                    # LoginPage, DashboardPage, NotFoundPage, placeholders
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
pip install -r requirements.txt
```

### 3. Frontend — install dependencies

```bash
cd frontend
npm install
```

---

## Running Locally (without Docker)

**Start PostgreSQL** (via Docker is easiest even in local-run mode):

```bash
docker compose up -d postgres
```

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

- API root: http://localhost:8000/api/v1
- Swagger docs: http://localhost:8000/docs
- Health check: http://localhost:8000/api/v1/health

**Run the frontend:**

```bash
cd frontend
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

## Running Tests

```bash
cd backend
pytest
```

Tests run against `ENVIRONMENT=testing`, which uses a separate database
name (`sentinelai_test`) via `TestingSettings`.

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

## Sprint 1 Scope Notes

- **No detection logic** (Sigma/Isolation Forest) yet — Sprint 2.
- **No AI agents / LangGraph / RAG** yet — Sprints 3–6.
- **No registration flow** — login only, with a mock-admin fallback
  defined in `backend/.env` (`MOCK_ADMIN_USERNAME` / `MOCK_ADMIN_PASSWORD`).
- **No dashboard business logic** — pages are shells wired to `/health`
  and `/version` only, to prove the frontend↔backend contract works.

---

## License

Internal / academic project — license to be finalized before public release.
