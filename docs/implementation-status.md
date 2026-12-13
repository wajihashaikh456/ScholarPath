# Implementation Status

The project brief is a specification, not evidence that its targets are achieved. This page distinguishes implemented code from verified data and measured results.

## Documentation

The repository now contains the requested [TRD](technical-requirements.md), [PRD](product-requirements.md), [UI/UX Brief](ui-ux-brief.md), [Backend Schema](backend-schema.md), [HLD](HLD.md), and [LLD](LLD.md). These documents describe the intended system and identify current gaps.

## Implemented in the repository

- FastAPI API with authentication, per-student profile persistence, profile export/deletion, and public catalog reads.
- Deterministic typed evaluators for GPA, degree, age, nationality, field, language, work experience, plus overall status handling.
- What-if simulation, gap classification/actions, six-dimension strength-map computation, planner, `.ics` export, and PDF report.
- Document extraction for PDF, DOCX, and images (image OCR requires host Tesseract), with upload suggestions returned for confirmation.
- Source fetch/search/quote validation, source hashes, fee/trust warnings, scheduled refresh, and LangGraph workflow with checkpoint/interrupt support.
- Next.js dashboard, chat stream, account controls, and Docker Compose setup.
- Candidate discovery now creates a manual-review record. An ACTIVE scholarship requires OFFICIAL trust, a named cycle, source verification date, and cycle review date. Redirecting source pages are rejected.
- Student-facing matches, gaps, strengths, and planner now use only active official cycle-reviewed entries with unexpired deadlines; admin maintenance retains review candidates.
- Added deterministic/property-style evaluator checks, source-fetch and quote contract checks, active-cycle/catalog-filter checks, and an API smoke journey. Latest run: **37 passed** using `.venv/Scripts/python.exe -m pytest backend/tests/test_engine_contracts.py -q`.

## Not complete or not measured

- **Verified catalog:** 0 programs are bundled. The requested 40-program goal is not complete. Seed and official-domain files remain deliberately empty until each official page, current cycle, eligibility requirements, and documents have been checked.
- **Catalog checklist coverage:** the schema and planner support source-specific document requirements, but no verified records exist to demonstrate coverage.
- **Live search:** Tavily/Brave integrations exist, but a live configured search run has not been recorded here; keys are needed at runtime.
- **Extraction evaluation:** no labeled gold set has been assembled, so precision/recall and the 90% target are unmeasured.
- **Broader test coverage:** current checks are not the full contract, graph-resume, security, authenticated API, or browser E2E suite in the TRD.
- **Deployment:** Docker configuration exists, but no cloud hosting has been configured or deployed. Hosting requires user-owned provider accounts, production secrets, and managed database settings.
- **Production hardening:** deployment-specific TLS, managed secret storage, database backups/encryption, rate limiting, retention operations, and security review remain deployment tasks.

## Catalog safety rule

Do not use empty seed configuration or sample records as a scholarship recommendation catalog. Search candidates and extraction output are not verified programs. Only promote records after an administrator has checked the official page and the exact cycle; otherwise keep them `NEEDS_MANUAL` or omit them.
