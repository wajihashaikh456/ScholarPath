# ScholarPath UI/UX Brief

## Design principles

- **Source first:** each program fact can be traced to its official page.
- **Clear uncertainty:** UNKNOWN is a visible state with an explanation and a next step.
- **Actionable:** each view helps the student decide what to do next.
- **Respectful:** gaps are shown as information, not failure or judgment.
- **Mobile first:** the main flows work on a phone and do not rely on color alone.

## Main views

| View | Main content and actions |
| --- | --- |
| Profile/onboarding | Form or chat, completeness cues, upload, review/confirm extracted facts. |
| Matches | Program cards, status, current-cycle deadline, trust and verification date, filters. |
| Program detail | Criterion table, student value, status, reason, source quote/link, required documents. |
| Gap Coach | Six dimensions, evidence, ranked gap actions, effort and deadline feasibility, what-if controls. |
| Planner | Source-specific checklist, target dates, completion controls, calendar export. |
| SOP review | Draft input and criterion-by-criterion advice with verified draft excerpts. |
| Chat/activity | Conversation, workflow handoffs, active tool, progress, and pending questions. |
| Account/data controls | Registration/login, profile export, and deletion. |

## Interaction and status language

Use both text and icon for every status. Suggested color mapping: green for ELIGIBLE, teal for LIKELY, orange for NOT_ELIGIBLE, gray for CLOSED, amber for criterion UNKNOWN, blue for OFFICIAL, and red warning for UNVERIFIED. Keep contrast accessible and avoid implying that a status predicts winning chances.

Show `source`, `cycle`, and `last checked` beside scholarship facts. Search results that have not passed review must be labeled as candidates and excluded from match cards. When the verified catalog is empty, explain that no official cycles are currently loaded; show no fabricated cards.

## Layout and accessibility

- Phone: single-column navigation among matches, coach, planner, and chat.
- Tablet/desktop: content area with an optional docked chat/activity panel.
- WCAG AA contrast, keyboard navigation, semantic labels, visible focus, and ARIA live announcements for streamed progress.
- Labels and icons accompany color. Use short, plain language and explain score scales and unknown values inline.

## Key flows

1. **First use:** create account, enter profile, upload optional document, review suggestions, save.
2. **Understand a match:** open details, inspect each requirement/source, answer any missing-information question.
3. **Improve:** read strength and gap evidence, compare a what-if change, add a feasible action to the planner.
4. **Prepare:** review source-specific documents, complete checklist tasks, export calendar.
5. **Source unavailable:** show the stale/review state with last verification context; do not style it as a current opportunity.

## Current product boundary

This brief describes intended user experience. The UI must not imply that the 40-program target, full catalog, or extraction accuracy target is already achieved. See [implementation status](implementation-status.md).
