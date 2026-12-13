# Product Requirements Document (PRD)

## Product vision

Help each student see which scholarships they can pursue, what information is still uncertain, what blocks other opportunities, and what to prepare before a verified deadline.

## Users

- A final-year student preparing for graduate study who needs to know which upcoming cycles fit.
- A working graduate who needs to account for experience and deadline feasibility.
- A first-generation student who needs plain explanations and trusted sources.
- A counselor who needs a sourced profile and gap summary for advising.

## Core user stories

1. As a student, I can build or edit a profile and confirm fields suggested from my CV.
2. I can view programs with a clear ELIGIBLE, LIKELY, NOT_ELIGIBLE, or CLOSED status.
3. I can see each requirement, my evaluated value, the reason, the official quote, and a source link.
4. When information is missing, I am asked instead of receiving a guess.
5. I can see profile gaps and ranked improvements whose unlock counts come from the actual simulator.
6. I can explore what-if changes without changing my saved profile.
7. I can see requirements for my documents, work toward a deadline, and export a calendar.
8. I can get feedback on an SOP against a program's stated criteria.
9. I can identify source trust warnings and verify a cycle on the official page.
10. I can export or delete my account data.

## Scope

**Core product:** profile, confirmed document extraction, official source discovery/review, deterministic matching, six-dimension strength map, gap simulation, source-backed checklist and planner, calendar/PDF export, SOP feedback, activity stream, and data controls.

**Not in scope:** application submission, scholarship-award prediction, immigration advice, reading authenticated portals, or making up missing cycle details. Voice/Urdu interface, reminders, and counselor multi-student tools are future ideas rather than current commitments.

## Product rules and status definitions

- **ELIGIBLE:** every hard, checkable criterion is met.
- **LIKELY:** no hard criterion is failed, but at least one hard requirement remains unknown or not checkable.
- **NOT_ELIGIBLE:** a hard criterion is not met.
- **CLOSED:** the current cycle has passed or the program is discontinued.
- **FIXABLE:** a student can work toward the gap, such as a test score or document.
- **TIME_BOUND:** progress depends on time, such as degree completion or experience.
- **FIXED:** a personal/program constraint is not actionable, and must not be presented as a to-do.

Soft preferences may describe strengths but do not decide eligibility.

## Success measures

| Measure | Target |
| --- | --- |
| Hard-criterion extraction precision and recall | ≥90% on a hand-labeled set of 30 official pages. |
| Eligibility correctness | 100% on published deterministic fixtures. |
| Gap action claim consistency | 100% against the same what-if simulation. |
| First profile-to-match time | Under five minutes in usability testing. |
| Stale program shown as current | Zero. |
| Student usability | At least 4/5 test users can explain their gap report. |

Targets are not results. The current verified catalog count and evaluation outcomes are reported in [implementation status](implementation-status.md).

## Product acceptance

No program is recommended unless its official source, cycle, and requirements have been reviewed. All recommendations show their verification context. Empty verified data means empty matches, gaps, and scholarship plans; the interface must say why rather than substitute sample or placeholder recommendations.
