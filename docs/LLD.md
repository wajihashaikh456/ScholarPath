# ScholarPath Low-Level Design (LLD)

## Backend modules

| Module | Responsibility |
| --- | --- |
| `backend/app/main.py` | FastAPI routes, authentication dependencies, request validation, lifespan setup, admin operations, SSE, and response assembly. |
| `backend/app/engine/models.py` | Pydantic profile, scholarship, criterion, match, gap action, and planner item models. |
| `backend/app/engine/evaluate.py` | Pure criterion evaluation and overall scholarship status. |
| `backend/app/engine/gaps.py` | Gap classification, explainable action generation, and effort/deadline ranking. |
| `backend/app/engine/simulate.py` | Applies a hypothetical profile change and re-runs the evaluator without saving. |
| `backend/app/engine/strength.py` | Computes academics, language, research, experience, leadership/service, and document-readiness signals against catalog demand. |
| `backend/app/engine/schedule.py` | Builds source-specific checklist and dated plan entries and emits calendar data. |
| `backend/app/catalog.py` | Loads and validates catalog seed records. |
| `backend/app/ingestion.py`, `trust.py`, `search.py`, `refresh.py` | Fetching, source trust checks, search provider calls, source quote validation, and change detection. |
| `backend/app/storage.py`, `auth.py` | SQL-backed student profiles/accounts and token operations. |
| `backend/app/graph/state.py`, `graph/builder.py` | Typed workflow state, routing, human-question interrupt/resume, and graph construction. |
| `backend/app/documents.py` | PDF, DOCX, and image text extraction for user-confirmed profile suggestions. |
| `backend/app/reports.py` | PDF gap report rendering. |

## Data model

- **Profile:** identity-independent student facts used by criteria, including degrees, GPA and scale, nationality, age/birth date, language tests, experience, interests, and evidence signals. Profiles are scoped to an authenticated student.
- **Scholarship:** stable ID, name, owner, official source URL, cycle label and review date, cycle status, trust level, deadline, source verification date, document requirements, and typed criteria. ACTIVE validation requires official trust plus a named, reviewed cycle and source verification date.
- **Criterion:** a discriminated type with a stable ID, hard/soft flag, source quote, source URL, and criterion-specific threshold/value. Implemented kinds include GPA, degree, age, nationality, field, language, work experience, and free text.
- **DocumentRequirement:** named application item with source quote and URL; checklist completion is student-controlled.
- **CriterionResult:** criterion ID, status, observed value when available, reason, and source evidence.
- **MatchResult:** scholarship ID, overall result, and criterion results.
- **GapAction / PlanItem:** explainable proposed profile work, unlock IDs/counts, feasibility, effort, dates, and source evidence where relevant.

## Eligibility algorithm

For each scholarship, evaluate criteria independently. Missing required profile facts produce `UNKNOWN`; unsupported checks produce `NOT_CHECKABLE`. GPA values are compared only when scales agree or the source explicitly states an equivalence. Age and thresholds use the source operator and current date. Overall status precedence is:

1. Closed status or elapsed known deadline → `CLOSED`.
2. Any failed hard criterion → `NOT_ELIGIBLE`.
3. Any unknown hard criterion → `LIKELY`.
4. All hard criteria met → `ELIGIBLE`.

Soft criteria can inform strengths and explanations but do not make a student ineligible.

## API surface

The API exposes health/system status; registration/login/account deletion; profile read/update/export/delete; match listing; scholarship listing/detail; gap actions/report/what-if; strength map; planner and `.ics`; chat, SSE chat, and question answers; profile document upload; SOP review; PDF gap report; and admin discovery/search/refresh/manual ingestion. Student APIs use bearer authentication. Admin catalog routes use the admin token header. The generated OpenAPI document at `/docs` is the request/response contract.

## Catalog verification lifecycle

1. Candidate URL must use HTTPS and pass configured domain trust checks.
2. Fetch records source text/hash and fetch time; failures do not produce verified catalog entries.
3. Extraction outputs typed criteria, deadline, and documents with source quotes.
4. Validation requires each quote to be present in fetched text and each record to pass schema checks.
5. A human verifies the official page, exact application cycle, deadline, eligibility, and documents before promotion.
6. Refresh hash changes require review; expired deadlines or failed refreshes do not stay as active recommendations.

The seed catalog intentionally contains no unverified examples. Do not count a discovery candidate as one of the verified programs.

## Workflow state and persistence

The LangGraph state holds the current intent, profile snapshot, match/gap/plan/SOP outputs, pending questions, and routing metadata. A thread ID scoped to the authenticated student identifies checkpointed state. Interrupts wait for a validated student answer; the profile version change invalidates dependent results. SQLite is suitable for local checkpointing; PostgreSQL is intended for hosted multi-instance use.

## Search and extraction contracts

Search integrations are optional and configured by provider. Search results are discovery candidates only. Fetch and extraction are separate from promotion. Quote validation is exact after text normalization; an invalid quote or unsupported criterion must be rejected or held for review. Provider credentials are loaded from environment variables and must not be returned in API responses or logs.

## Failure behavior

- Empty catalog: return empty match/gap/planner scholarship results and expose catalog status clearly.
- Missing profile facts: preserve uncertainty; do not infer eligibility.
- Source fetch/search failure: return a bounded error or stale record state; one source failure must not corrupt unrelated results.
- LLM unavailable: deterministic matching and planning remain usable; optional explanation/review features return a clear unavailable response.
- Unsupported uploads: reject with a validation error and do not persist raw content.

## Frontend mapping

`frontend/app/page.tsx` owns the dashboard shell, `ToolsPanel.tsx` presents match/gap/planner/SOP tools, `AuthPanel.tsx` handles account access, and `api.ts` centralizes typed API calls and token handling. Backend OpenAPI is the source of truth for endpoint contracts. The user interface must show source links and verification dates wherever it displays program rules.

## Verification plan

Required automated coverage is tracked in the implementation status: boundary/unit tests for evaluators and planner; property tests for monotonicity and unlock-count invariants; recorded-response contract tests for search/fetch errors; graph interrupt/resume tests; extraction metrics against a labeled source set; API/auth/SSE tests; and Playwright onboarding-to-calendar flow. Accuracy claims must report labeled-set size and method and must not be inferred from a small or empty fixture.
