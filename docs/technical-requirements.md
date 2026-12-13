# Technical Requirements Document (TRD)

## Purpose and boundaries

ScholarPath collects a student profile, discovers scholarship sources, evaluates structured requirements deterministically, explains gaps, and helps plan application tasks. It does not submit applications, estimate award probability, provide immigration/legal advice, or access login-only portals. This document records the requested product requirements; implementation status is tracked separately in [implementation-status.md](implementation-status.md).

## Functional requirements

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| TR-01 | Create/edit profiles through form and conversation; retain education, GPA scale, nationality, age, tests, experience, research/service, goals, and documents. | Profile API and UI preserve supported fields. |
| TR-02 | Parse PDF, DOCX, and image CV/transcript uploads into suggestions requiring student confirmation. | Upload contract and confirmation flow. |
| TR-03 | Discover scholarship candidates from reviewed official seed URLs and configured live search. | Search results are candidates only; promotion requires review. |
| TR-04 | Extract requirements, cycle/deadline, and documents with source quote, URL, and confidence. | Quote validation rejects unsupported text. |
| TR-05 | Evaluate criteria in code as MET, NOT_MET, UNKNOWN, or NOT_CHECKABLE and overall status as ELIGIBLE, LIKELY, NOT_ELIGIBLE, or CLOSED. | Unit/boundary tests; no LLM override. |
| TR-06 | Ask about missing or ambiguous profile facts through a resumable workflow. | Interrupt and answer/resume tests. |
| TR-07 | Classify gaps and rank improvements by simulated unlocks, feasibility, and effort. | Claimed unlocks equal what-if result. |
| TR-08 | Show six strength dimensions: academics, language, research, experience, leadership/service, and document readiness. | Six populated response dimensions; evidence linked to sources. |
| TR-09 | Support unsaved what-if profile changes and compare resulting matches. | Simulation does not persist profile. |
| TR-10 | Produce per-program source-specific document checklists, deadline plan, and `.ics` export. | Every item carries evidence where the source provides it. |
| TR-11 | Review SOP drafts against stated program criteria; verify draft evidence quotes and word limits in code. | Invalid quote and word-limit tests. |
| TR-12 | Stream workflow activity to the UI and retain per-student conversation checkpoints. | SSE/API and checkpoint tests. |
| TR-13 | Refresh sources, detect changed page hashes, and close or mark stale records for review. | Recorded-source refresh tests. |
| TR-14 | Attach official source URL and verification date to displayed program facts. | API and UI contract checks. |
| TR-15 | Export a gap report and allow account/profile export and deletion. | API response and account isolation tests. |

## Non-functional requirements

- Matching 100 structured catalog entries should complete within 3 seconds on the reference deployment.
- Eligibility, deadline arithmetic, simulation, and action counts must remain deterministic and testable.
- A failed source must not invalidate unrelated source records; unverified records must not appear as recommendations.
- Student profile data is private, exportable, and deletable. Uploaded files should be discarded after extraction; secrets must be deployment-managed.
- Extraction target: at least 90% precision and recall for hard criteria on a labeled 30-page gold set. This is a target, not a measured result until the set exists and is run.
- Accessibility target: WCAG AA, keyboard support, and mobile-first behavior.
- Extraction must be cached by source content hash; unchanged pages should not incur repeated model calls.

## Data and trust requirements

Each recommendation must be based on an official source and a named cycle checked by an administrator. Every criterion and document requirement needs a source quote that matches fetched text. Search discovery alone never promotes an item. Unknown dates remain unknown; dates from prior cycles must never be projected. GPA scales cannot be converted unless the source states the conversion.

`data/seed_sources.yaml` and `data/official_domains.yaml` are intentionally empty until source owners, official domains, current cycle, and rules are individually checked. The empty seed is not a recommendation catalog.

## Runtime configuration

Configuration is supplied through environment variables documented in `.env.example`: provider/model and API keys, search provider credentials, SQL database and checkpoint URLs, CORS origins, refresh schedule, time zone, upload limits/retention, JWT secret, and admin token. Real secrets must not be committed or emitted in logs.

## Quality and release gates

Release evidence should include evaluator boundary tests, property checks for monotonic improvements and action claim invariants, fetch/search contract tests for success and failure responses, graph interrupt/resume tests, extraction metrics on labeled gold data, authenticated API tests, and browser end-to-end onboarding through planner export. Do not describe a target as achieved until measured results and dataset size are recorded.

## Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Cycles and pages change | Record verification dates and hashes; changed material returns to review. |
| Extraction invents a rule | Quote validation, confidence/review gates, and deterministic eligibility. |
| Page contains malicious instructions | Treat page text as untrusted data; keep decision rules outside the model. |
| Scam or fee request | Reviewed official-domain allowlist and visible warnings. |
| CGPA scales mismatch | Return UNKNOWN unless official equivalence is stated. |
| Source is blocked | Keep it out of active recommendations and show a review/stale state. |
