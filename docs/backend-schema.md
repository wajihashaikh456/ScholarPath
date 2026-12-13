# Backend Schema and API Contract

This document describes the current backend contract. The repository currently uses SQL tables for users, profiles, and chat-thread ownership; scholarship records are YAML-backed. The richer relational catalog schema in the original project brief is a future migration design and must not be mistaken for deployed tables.

## Persistence

### SQL tables

- **users:** student UUID, unique email, password hash.
- **profiles:** student UUID, JSON-serialized validated `Profile`, profile version.
- **chat_threads:** student UUID and thread ID association.

Profiles and users share the same SQL engine configured with `DATABASE_URL`. Workflow checkpoints use the separately configured `CHECKPOINT_DB_URL` (SQLite locally or PostgreSQL in hosted use). Scholarship seeds live at `data/seed_sources.yaml`; source hashes at `data/source_hashes.yaml`; reviewed source hosts at `data/official_domains.yaml`.

### Pydantic domain models

- **Degree:** level, field, institution, GPA, scale, completion flag, graduation year.
- **LanguageTest:** test, overall/section values, date taken.
- **Profile:** birth date/nationality/gender/age, degrees, language results, work years, research/publications, awards, service/leadership, financial need, prior scholarships, document readiness, targets, and document names.
- **Criterion:** discriminated union for `MIN_GPA`, `DEGREE_REQUIRED`, `MIN_AGE`, `MAX_AGE`, `NATIONALITY`, `FIELD`, `LANGUAGE_MIN`, `WORK_EXPERIENCE`, and `FREE_TEXT`; includes hardness, source quote/URL, confidence, and review flag.
- **DocumentRequirement:** name, source quote/URL, confidence, and review flag.
- **Scholarship:** stable ID, name/owner, official source URL, status, trust, warnings, deadline, cycle label, cycle/source review dates, documents, criteria, and optional essay limit. `ACTIVE` requires official trust, named cycle, source verification date, and cycle review date.
- **CriterionResult / MatchResult:** per-rule status, observed value/reason, evidence, and overall status.
- **GapAction / PlanItem:** hypothetical change, unlocked programs, feasibility/effort, source-backed checklist item and target date.

## Status enums

Criterion: `MET`, `NOT_MET`, `UNKNOWN`, `NOT_CHECKABLE`.

Overall: `ELIGIBLE`, `LIKELY`, `NOT_ELIGIBLE`, `CLOSED`.

Catalog: `ACTIVE`, `CLOSED`, `STALE`, `NEEDS_MANUAL`.

## REST endpoints

| Method and path | Purpose | Access |
| --- | --- | --- |
| `GET /health`, `GET /system/status` | Liveness and feature/config status. | Public |
| `GET /auth/config`, `POST /auth/register`, `POST /auth/login` | Auth setup and access token. | Public |
| `DELETE /account` | Delete authenticated account and related user data. | Student token |
| `GET/PUT/DELETE /profile`, `GET /profile/export` | Read, save, remove, and export profile. | Student token |
| `POST /profile/upload` | Extract suggested fields from an uploaded file. | Student token |
| `POST /matches`, `GET /matches`, `GET /scholarships`, `GET /scholarships/{id}` | Evaluate or inspect programs. | Matches require student token; catalog read is public |
| `GET /gap/actions`, `GET /gap/report`, `POST /gap/whatif`, `GET /profile/strength` | Gap analysis, simulation, strength map. | Student token for profile-scoped results |
| `GET /planner`, `GET /planner/calendar.ics`, `GET /reports/gaps.pdf` | Planner and exports. | Student token |
| `POST /chat`, `POST /chat/stream`, `POST /questions/{thread_id}/answer` | Workflow conversation, SSE, and interrupt answer. | Student token |
| `POST /sop/review` | Evidence-checked essay feedback. | Student token |
| `POST /admin/search`, `/admin/discover`, `/admin/ingest`, `/admin/refresh` | Candidate search, source intake, reviewed promotion, refresh. | Admin token |

FastAPI `/docs` is the precise generated request/response contract.

## Promotion and verification invariants

1. Search is discovery only.
2. Fetch requires HTTPS and an allowlisted host; redirects are rejected.
3. Every requirement/document quote must occur in fetched text after normalization.
4. Discovery creates `NEEDS_MANUAL` records. Only the separate admin ingestion flow may promote a candidate, and ACTIVE requires explicit cycle and review dates.
5. A content hash change, failed fetch, missing cycle, weak extraction, or trust warning blocks ACTIVE status.

## Workflow and streaming

The graph state holds intent, profile snapshot, result/gap/plan/SOP outputs, pending questions, and routing data. A checkpoint thread is scoped to the authenticated student. The stream emits workflow activity and supports the client activity timeline; answers resume an interrupted graph. Exact event payloads are defined by the implementation in `backend/app/main.py` and should be treated as an API contract when adding clients.

## Known schema gaps

The brief proposed relational scholarship/source/criterion/deadline/result/application/SOP/event tables and vector search. Those are not all present in the current implementation; the current YAML catalog and result-on-request design should be described accurately until a migration is implemented.
