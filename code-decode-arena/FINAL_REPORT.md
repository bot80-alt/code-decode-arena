# Code Decode Arena — Final Report

## Architecture

Monorepo at `code-decode-arena/` with:

- `frontend/` — React + TypeScript + Vite + Tailwind + Monaco + Axios
- `backend/` — FastAPI + SQLAlchemy + Alembic + JWT/Argon2id + slowapi
- `judge/` — standalone `cda_judge` package (subprocess sandbox)
- `database/questions.pdf` — official source of truth for scenarios

Flow: Browser → FastAPI (auth, contest, scoring) → Judge engine (compile/run/compare) → PostgreSQL.

## Frontend

Minimal dark UI: Login/Register, Dashboard, Instructions, Rounds, Challenge (split scenario/editor), Leaderboard, Admin (input format + test cases). Access token in memory/localStorage; refresh token in HttpOnly cookie with single-flight refresh guard.

## Backend

REST under `/api` with envelope `{ success, data, error }`. OpenAPI at `/docs`. Roles enforced server-side (`participant` / `admin`). Contest timer authoritative; submissions rejected when contest closed.

## Database

Tables: users, contests, rounds, questions, test_cases, submissions, submission_results, scores, leaderboard_entries, refresh_tokens, audit_logs. Alembic migration: `backend/alembic/versions/001_initial.py`.

## Auth

- Register / Login / Refresh / Logout / Me
- Argon2id password hashes
- Short-lived JWT access tokens
- Refresh tokens hashed at rest, HttpOnly cookies, rotation + revocation
- Audit logs for auth and admin actions (no secrets)

## Judge sandboxing

- Never executes code in the FastAPI process address space as eval; uses temp dirs + `subprocess` (`shell=False`)
- Languages: Python, C++, Java
- Output compare: CRLF/LF normalize, trailing spaces/newlines stripped, exact match
- Windows: wall-clock timeout + process kill
- Linux/cloud: `resource.setrlimit` for CPU and address space via `preexec_fn`
- Statuses: PENDING, RUNNING, ACCEPTED, WRONG_ANSWER, COMPILATION_ERROR, TIME_LIMIT_EXCEEDED, MEMORY_LIMIT_EXCEEDED, RUNTIME_ERROR, SYSTEM_ERROR

## PDF import

`python -m app.scripts.seed_questions` parses `database/questions.pdf` with pypdf.

Verified parse: **20 questions** (5 easy, 5 medium, 5 easy-medium, 5 hard). Round 1 = non-hard; Round 2 = hard (with PDF choose 1–2 note).

**No invented stdin/stdout or test cases.** `input_format` left null for admin configuration.

## APIs

| Area | Prefix |
|------|--------|
| Auth | `/api/auth/*` |
| Dashboard / rounds / questions / leaderboard | `/api/dashboard`, `/api/rounds`, `/api/questions`, `/api/leaderboard` |
| Submissions | `/api/submissions/run`, `/submit`, list |
| Admin | `/api/admin/*` |

## Security

Parameterized ORM queries; no shell injection; path-isolated judge workdirs; hidden tests never in participant payloads; role checks on admin routes; rate limits on auth/run/submit; JWT secrets server-only.

## Tests

```text
cd backend
$env:PYTHONPATH=".;../judge"
$env:RATE_LIMIT_ENABLED="false"
python -m pytest tests -q
# 14 passed (judge + auth/privacy/scoring/contest-closed + PDF parse)
```

## Build status

- Backend package installs via `pip install -e ".[dev]" -e ../judge`
- Frontend `npm run build` (Vite production bundle)
- PostgreSQL must be running for live migrate/seed (`DATABASE_URL` in `.env`)

## Running instructions

1. Start PostgreSQL and create DB `code_decode_arena`
2. Copy `.env.example` → `.env` and edit secrets/URL
3. Backend:

```bash
cd backend
python -m venv .venv
.\.venv\Scripts\activate   # Windows
pip install -e ".[dev]" -e ../judge
alembic upgrade head
python -m app.scripts.seed_questions
uvicorn app.main:app --reload --port 8000
```

4. Frontend:

```bash
cd frontend
npm install
npm run dev
```

5. Default admin from env: `admin@example.com` / `AdminPass123!`

6. Cloud: set `COOKIE_SECURE=true`, strong `JWT_SECRET_KEY`, Linux workers for full `resource` limits, HTTPS CORS origin.
