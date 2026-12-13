# ScholarPath

ScholarPath is a scholarship research and application-planning web app. It helps a student compare their profile with scholarship requirements, see which facts are missing, and organize source-backed application tasks. Eligibility is decided by deterministic Python code; an optional language model can help interpret source pages and give writing feedback, but does not decide eligibility.

The repository currently contains **no bundled scholarship programs**. That is intentional: the YAML catalog must only contain programs whose official source and current cycle have been checked. As a result, a fresh checkout returns empty match and scholarship-plan results until verified entries are added.

## Live Deployment

- **Frontend (Vercel):** [https://scholar-path-eta.vercel.app/](https://scholar-path-eta.vercel.app/)
- **Backend API (Railway):** [https://scholarpath-production-6feb4a53.up.railway.app/](https://scholarpath-production-6feb4a53.up.railway.app/)
- **API Docs (Swagger UI):** [https://scholarpath-production-6feb4a53.up.railway.app/docs](https://scholarpath-production-6feb4a53.up.railway.app/docs)

## Features in the code

- Profile editing and persistence, account registration/login, profile export, and account deletion.
- Deterministic checks for GPA and scale, degree, age, nationality, field, language scores, and work experience.
- Per-criterion statuses (`MET`, `NOT_MET`, `UNKNOWN`, `NOT_CHECKABLE`) and overall statuses (`ELIGIBLE`, `LIKELY`, `NOT_ELIGIBLE`, `CLOSED`).
- What-if profile simulation, gap classification and ranked actions, and a six-dimension profile-strength response.
- Planner and source-specific document checklist generation, `.ics` calendar export, and PDF gap report.
- PDF/DOCX text extraction and image OCR suggestions. Extracted fields are returned for confirmation and are not saved automatically.
- Optional SOP feedback with code-checked word counts and evidence quotes.
- Optional LangGraph chat workflow with interrupt/resume questions and server-sent activity events.
- Admin-only search, official-source fetch, quote validation, manual ingestion, and scheduled source refresh.
- A catalog gate: student-facing features use only active, official entries with a named cycle and source/cycle review dates; expired entries are filtered out.

The strength map reports catalog demand and profile signals. Research, leadership/service, and some document-readiness values use heuristics; they are not award predictions.

## Architecture and request flow

### Stack

| Layer | Implementation |
| --- | --- |
| Web UI | Next.js 16, React 19, TypeScript |
| API | FastAPI, Python 3.11+, Pydantic 2 |
| Eligibility/planning | Python modules under `backend/app/engine/` |
| Chat workflow | LangGraph with SQLite or PostgreSQL checkpointing |
| Student storage | SQLAlchemy with SQLite by default; PostgreSQL URLs are supported |
| Scholarship catalog | YAML files under `data/` |
| HTTP clients | `httpx` for source fetch, search, and model provider calls |
| Search providers | Tavily or Brave Search API (optional) |
| Model providers | OpenAI Chat Completions or Anthropic Messages API (optional) |
| File/report tooling | PyMuPDF, python-docx, Pillow, pytesseract, ReportLab |

The OpenAI and Anthropic integrations use HTTP requests via `httpx`; this repository does not use their provider SDKs. Local development does not require a model or search API key for deterministic profile and eligibility features.

### Student request flow

1. `frontend/app/page.tsx` renders the dashboard; `ToolsPanel.tsx` contains match, strength/gap, planner, upload, SOP, and chat interactions. `frontend/app/api.ts` sends requests to the configured API and attaches a bearer token from browser session storage when present.
2. `backend/app/main.py` handles the request. In development (`APP_ENV=development`), profile calls without a token use the local `local-demo` profile. In production, registration/login returns a JWT and student routes require it.
3. Student/profile data is read from or written to the SQL tables initialized in `backend/app/storage.py`. The current SQL storage contains users, profiles, and chat-thread associations; scholarship records are not stored in SQL.
4. `backend/app/catalog.py` loads `data/seed_sources.yaml`. `load_verified_catalog()` filters out manual-review, stale, closed, unofficial, expired, or incompletely reviewed entries before they reach student matches, gaps, strengths, or planning.
5. `backend/app/engine/evaluate.py` evaluates each criterion. `gaps.py`, `simulate.py`, `strength.py`, and `schedule.py` build deterministic follow-on results. These steps do not need an LLM.

### Discovery and source-review flow

1. An administrator can call `/admin/search` to obtain candidates from Tavily or Brave. Search results are candidates, not scholarship recommendations.
2. `/admin/discover` fetches an allowlisted HTTPS URL, extracts page text with BeautifulSoup, and can ask the configured model to structure requirements. New discoveries are stored as `NEEDS_MANUAL`.
3. `/admin/ingest` validates supplied criterion and document quotes against freshly fetched page text. Promotion to `ACTIVE` requires official trust, a named cycle, review dates, criteria, and no outstanding review flags or trust warnings.
4. The APScheduler job calls `backend/app/refresh.py` on the `REFRESH_CRON` schedule. It checks source hashes and quotes; changed or failed sources are held for review or marked stale.

Only exact official domains listed in `data/official_domains.yaml` can be fetched. Both `data/official_domains.yaml` and `data/seed_sources.yaml` are intentionally empty in this checkout.

### Chat flow

The app lifespan in `backend/app/main.py` initializes a LangGraph checkpointer and graph. `backend/app/graph/builder.py` classifies the request, optionally asks the LLM to route it, checks for required profile facts, then routes to a profile, eligibility, gap, planner, or SOP node. Missing facts use a LangGraph interrupt; `/questions/{thread_id}/answer` resumes it. `/chat/stream` emits `agent`, `message`, `questions`, and `done` SSE events.

### Repository map

```text
backend/app/
  main.py                 FastAPI routes, authentication, app lifespan, admin workflows
  auth.py                 Password hashing and JWT issue/validation
  storage.py              SQLAlchemy account/profile/chat-thread storage
  catalog.py              YAML catalog loading and verified-catalog filter
  ingestion.py            HTTPS source fetch and source-quote checks
  search.py               Tavily and Brave search clients
  refresh.py              Scheduled page/hash refresh
  trust.py                Source warning checks
  documents.py            PDF/DOCX/image parsing and profile suggestions
  llm.py                  Optional OpenAI/Anthropic HTTP calls
  graph/                  LangGraph state, routing, and workflow nodes
  engine/                 Domain models, eligibility, gaps, simulation, strength, planner
  reports.py              PDF gap report
backend/tests/            Eligibility, source-contract, and API smoke tests
frontend/app/             Next.js dashboard, auth, API helper, styles
data/                     Catalog seeds, domain allowlist, source hashes, effort estimates
docs/                     Requirements, product, UI/UX, schema, HLD, LLD, status
```

## Getting started

### Prerequisites

- Python 3.11 or newer. The backend Docker image uses Python 3.12.
- Node.js 22 and npm for the frontend (the frontend Docker image uses Node 22).
- Docker Desktop and Docker Compose only if using the container workflow.
- Optional: an OpenAI or Anthropic API key for model-backed extraction, routing assistance, and SOP feedback.
- Optional: a Tavily or Brave Search API key for admin search discovery.
- Optional: the Tesseract OCR application for image uploads. PDF and DOCX parsing do not require it. The backend Dockerfile does not install the Tesseract system application.
- Optional for production: a PostgreSQL database. SQLite is the default for local use.

### Configure environment

From the repository root, create a local `.env` from the example:

```powershell
Copy-Item .env.example .env
```

The app loads this root `.env` without overriding already-set process environment variables. Replace the development JWT/admin placeholders with strong unique values before exposing the app beyond local development. Do not commit real credentials.

| Variable | Use |
| --- | --- |
| `LLM_PROVIDER` | Optional model provider: `openai` or `anthropic`. |
| `LLM_MODEL` | Model identifier sent to the chosen provider. |
| `OPENAI_API_KEY` | Credential for OpenAI Chat Completions. |
| `ANTHROPIC_API_KEY` | Credential for Anthropic Messages. |
| `SEARCH_PROVIDER` | Optional search provider: `tavily` or `brave`. |
| `TAVILY_API_KEY` | Tavily search credential. |
| `BRAVE_API_KEY` | Brave Search credential. |
| `DATABASE_URL` | SQLAlchemy URL for account/profile storage; defaults to `sqlite:///./scholarpath.db`. |
| `CHECKPOINT_DB_URL` | LangGraph checkpoint URL; defaults to `sqlite:///./checkpoints.db`; accepts PostgreSQL URLs. |
| `JWT_SECRET` | Secret used to sign/validate JWTs; must be at least 32 characters when issuing tokens. |
| `ADMIN_TOKEN` | Shared token required by `/admin/*` routes via `X-Admin-Token`. |
| `APP_ENV` | Set to `production` to require sign-in for student profile routes; defaults to `development`. |
| `CORS_ORIGINS` | Comma-separated allowed browser origins; defaults to `http://localhost:3000`. |
| `REFRESH_CRON` | APScheduler cron expression for source refresh; default is `0 3 * * 1` (Monday at 03:00 UTC). |
| `TIMEZONE` | Time zone used for application-local dates; defaults to `Asia/Karachi`. |
| `NEXT_PUBLIC_API_URL` | API origin embedded in the Next.js browser bundle at build time; defaults to `http://localhost:8000`. |
| `EMBEDDING_MODEL` | Present in `.env.example`, but not currently read by application code. |
| `LANGSMITH_API_KEY` | Present in `.env.example`, but tracing is not currently wired in application code. |
| `MAX_FETCH_CONCURRENCY` | Present in `.env.example`, but current source refresh does not use it. |
| `FILE_TTL_HOURS` | Present in `.env.example`, but uploads are processed in memory and this setting is not currently read. |

### Run the backend

PowerShell:

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[test]"
uvicorn app.main:app --reload
```

The API is at `http://localhost:8000`; interactive OpenAPI docs are at `http://localhost:8000/docs`.

### Run the frontend

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`. If the API is hosted somewhere else, set `NEXT_PUBLIC_API_URL` in the frontend build environment before `npm run build` (or in `frontend/.env.local` for local development). Next.js embeds this public variable into browser code during the build.

### Run both services with Docker Compose

From the repository root, after creating `.env`:

```powershell
docker compose up --build
```

Compose exposes the frontend on port `3000` and API on port `8000`. Its API service uses SQLite files in the mounted `data/` directory and mounts that same directory for catalog/config files. This Compose file is a local setup; it does not deploy the app to a hosted provider.

## Usage

### Browser workflow

1. Open the dashboard and complete the profile fields.
2. Save the profile to load match and gap results from the verified catalog.
3. Use the Gap Coach for requirements, source evidence, strength dimensions, and what-if changes.
4. Use Planner to review document/deadline tasks and download an `.ics` calendar or PDF gap report.
5. Upload a PDF, DOCX, or image to receive suggested profile fields; review and confirm before saving.
6. Submit an SOP draft from Essay Review. Word count is deterministic; rubric feedback requires a configured model provider.

When the verified catalog is empty, match, gap, and scholarship schedule sections will not contain program results. The app does not substitute sample recommendations.

### Useful API calls

Health and catalog status:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/system/status
curl http://localhost:8000/scholarships
```

Register in local development:

```bash
curl -X POST http://localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"student@example.com","password":"a-long-local-password"}'
```

Use the returned `access_token` as a bearer token for student routes when authentication is enabled. The frontend stores it in `sessionStorage`.

Main route groups:

| Routes | Purpose |
| --- | --- |
| `/auth/*`, `/account` | Auth configuration, registration/login, account deletion. |
| `/profile*` | Read/update/delete/export profile and upload a document. |
| `/matches`, `/scholarships*` | Evaluate profile or read verified catalog entries. |
| `/gap/*`, `/profile/strength` | Gaps, actions, what-if evaluation, strength response. |
| `/planner*`, `/reports/gaps.pdf` | Checklist/timeline and exports. |
| `/chat*`, `/questions/{thread_id}/answer` | Workflow conversation, SSE stream, and interrupt response. |
| `/sop/review` | Essay review against the selected verified program. |
| `/admin/search`, `/admin/discover`, `/admin/ingest`, `/admin/refresh` | Admin-only source discovery and catalog maintenance. |

The exact request and response schemas are available from `/docs`.

### Add verified scholarship data

The seed file is `data/seed_sources.yaml`, and the fetch allowlist is `data/official_domains.yaml`. Both are intentionally empty in this checkout. Before adding a program, verify the official page, current cycle, deadlines, criteria, and document requirements. `/admin/search` only returns candidates; `/admin/discover` leaves a record in manual review. `/admin/ingest` re-fetches the official page and rejects criteria/document quotes that are absent from its text. Student-facing features exclude records unless they are active, official, cycle-reviewed, and not expired.

Admin requests use the `X-Admin-Token` header. Discovery that requires model extraction needs `LLM_PROVIDER`, `LLM_MODEL`, and the matching provider key. Search needs `SEARCH_PROVIDER` and its API key.

### Tests

Install the optional test dependencies with `python -m pip install -e ".[test]"` from `backend/`, then run:

```powershell
python -m pytest tests/test_engine_contracts.py -q
```

The current suite covers evaluator boundaries and monotonicity cases, cycle/catalog gating, quote/fetch behavior, and a small API smoke flow. It is not the full browser E2E suite or extraction gold-set evaluation.

## Current limits

- There are zero bundled verified programs; the goal of 40 has not been reached.
- No labeled extraction gold set is present, so extraction precision/recall targets are unmeasured.
- Search and model features need external credentials; live provider calls have not been executed by the test suite.
- OCR requires a separately installed Tesseract executable.
- PostgreSQL is supported by configuration and dependencies, but the repository does not include a hosted database deployment configuration.
- The current tests are not a full browser E2E, security, graph-resume, or provider-contract suite.

## Design documents

- [Technical Requirements](docs/technical-requirements.md)
- [Product Requirements](docs/product-requirements.md)
- [UI/UX Brief](docs/ui-ux-brief.md)
- [Backend Schema](docs/backend-schema.md)
- [High-Level Design](docs/HLD.md)
- [Low-Level Design](docs/LLD.md)
- [Implementation Status](docs/implementation-status.md)
