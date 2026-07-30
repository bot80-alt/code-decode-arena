# Code Decode Arena

Competitive programming platform where participants decode long industry scenarios (Python, C++, Java).

## Monorepo layout

```text
code-decode-arena/
├── frontend/   # React + TypeScript + Vite + Tailwind + Monaco
├── backend/    # FastAPI + SQLAlchemy + Alembic
├── judge/      # Local sandboxed execution engine
├── database/   # PDF source + seed helpers
├── .env.example
└── README.md
```

## Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 14+
- Compilers: `python`, `g++`, `javac` / `java` (JDK 17+)

## Quick start (local)

### 1. Database

```bash
createdb code_decode_arena
# or via psql: CREATE DATABASE code_decode_arena;
```

### 2. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp ../.env.example ../.env   # edit DATABASE_URL and secrets
alembic upgrade head
python -m app.scripts.seed_questions
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

Default admin (from `.env`): `admin@example.com` / `AdminPass123!`

## Judge notes

- **Windows (local):** subprocess isolation with wall-clock timeouts and process kill. Memory cgroups/`resource` are not available natively.
- **Linux (cloud):** same judge API; `resource.setrlimit` enforces CPU and address-space limits in the child process.

Never executes participant code inside the FastAPI request process.

## PDF questions

Official source: `database/questions.pdf`. Seed imports scenarios verbatim and leaves `input_format` / test cases empty for admin configuration (PDF omits formal stdin/stdout specs).

## Cloud deploy checklist

1. Set strong `JWT_SECRET_KEY`, `COOKIE_SECURE=true`, production `DATABASE_URL`.
2. Serve frontend behind HTTPS; set `CORS_ORIGINS` to the real origin.
3. Ensure judge binaries exist on the worker image; prefer Linux for full resource limits.
4. Run migrations + seed on first deploy.
5. Restrict OS user running the judge process where possible.

## Final Report

See [FINAL_REPORT.md](FINAL_REPORT.md) for Architecture, Auth, Judge, PDF import, APIs, Security, Tests, Build Status, and Run instructions.

### Test status (local verification)

- Judge + API tests: **14 passed** (`pytest tests` with `RATE_LIMIT_ENABLED=false`)
- PDF seed parser: **20/20 questions** extracted (no invented I/O)
- Live `alembic upgrade` / DB seed require a running PostgreSQL instance (`DATABASE_URL`)

