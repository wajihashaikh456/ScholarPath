# ScholarPath High-Level Design (HLD)

## Purpose and scope

ScholarPath helps a student maintain a profile, discover scholarship programs, compare profile facts with published requirements, understand gaps, and plan application work. It does not submit applications or estimate award probability. Eligibility is determined by Python rules; language models may extract or explain information but cannot override rule results.

## System context

```mermaid
flowchart LR
  Student --> Web[Next.js dashboard]
  Web -->|HTTPS REST and SSE| API[FastAPI service]
  API --> Graph[LangGraph workflow]
  Graph --> Rules[Deterministic engine]
  Graph --> LLM[Optional LLM provider]
  API --> DB[(SQL database: profiles and accounts)]
  Graph --> Checkpoint[(SQLite or PostgreSQL checkpoints)]
  API --> Sources[Official scholarship pages]
  API --> Search[Optional Tavily or Brave search]
  API --> Files[Temporary document parsing]
```

## Main components

- **Next.js dashboard:** profile editing, match and gap views, six-dimension strength map, document checklist, planner, SOP review, and chat activity stream.
- **FastAPI application:** authentication, profile and account APIs, match/gap/planner APIs, upload parsing, reporting, discovery, ingestion, and refresh operations.
- **LangGraph workflow:** routes student requests to profile, eligibility, gap, planner, or SOP steps; checkpoints conversations and pauses for answers when needed.
- **Eligibility engine:** evaluates typed criteria with `MET`, `NOT_MET`, `UNKNOWN`, or `NOT_CHECKABLE`, then computes overall status deterministically.
- **Catalog and ingestion:** stores source-backed program records. Only verified current-cycle records may be used as recommendations. An empty seed list yields no recommendations.
- **Persistence:** SQL storage for student accounts/profiles and a configurable checkpoint store. SQLite supports local use; PostgreSQL is the production target.
- **External services:** optional LLM, search API, official program sites, and optional Tesseract for image OCR.

## Key flows

### Match

1. The student signs in and saves a profile.
2. The API loads only eligible catalog records and evaluates each criterion in code.
3. Each criterion result includes its evidence and reason; the UI links to the official source and verification date.
4. If profile facts are missing, the result remains uncertain and the workflow can ask the student for those facts.

### Discovery and catalog update

1. An administrator searches or supplies an official page.
2. The service checks the domain, fetches and extracts page text, and validates every extracted quote against that text.
3. A reviewer checks cycle, eligibility, deadline, and documents before promoting the record.
4. Refresh detects source changes and marks records for review or stale; changed material is not silently treated as verified.

### Gap and plan

1. The gap engine uses match results and what-if evaluation to find profile improvements that change eligibility.
2. It ranks useful actions and labels timing and effort assumptions.
3. The planner creates dated document tasks from verified deadlines and source-specific requirements, with calendar export.

## Trust boundaries and safety

- Student endpoints require a student token; catalog administration requires an admin token.
- External page text is untrusted input. Instructions embedded in a page cannot change eligibility rules.
- Eligibility, deadlines, gap unlock counts, and calendar dates come from code and verified structured data.
- Every promoted criterion/document requirement retains an official source URL and matching source quote.
- Uploaded files are parsed for suggested profile facts and require student confirmation before persistence.
- Production operation requires deployment-managed secrets, TLS, database backups/encryption, retention controls, and operational monitoring.

## Deployment shape

Local development uses Docker Compose or separate FastAPI and Next.js processes. A production deployment uses a hosted Next.js frontend, a containerized FastAPI service, managed PostgreSQL for profiles/checkpoints, HTTPS, and scheduled source refresh. Provider credentials are injected through deployment environment settings; they do not belong in tracked configuration.

## Current implementation limits

This document describes the current design, not a claim that every capability is complete. The seed catalog is deliberately empty pending per-cycle official verification. Refer to [implementation status](implementation-status.md) for measured completion and open work.
