from datetime import date, timedelta
from math import ceil

import yaml

from .evaluate import evaluate
from .models import GapAction, Profile, Scholarship
from .simulate import simulate
from ..catalog import ROOT


def effort_estimates() -> dict:
    path = ROOT / "data" / "effort_estimates.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def candidate_changes(profile: Profile, catalog: list[Scholarship]) -> list[tuple[dict, int]]:
    changes: list[tuple[dict, int]] = []
    estimates = effort_estimates()
    score_ladders: dict[str, set[float]] = {}
    work_ladder: set[float] = set()
    for scholarship in catalog:
        for criterion in scholarship.criteria:
            if criterion.kind == "LANGUAGE_MIN":
                thresholds = dict(criterion.min_by_test)
                if criterion.test and criterion.minimum is not None:
                    thresholds[criterion.test] = criterion.minimum
                for test, threshold in thresholds.items():
                    score_ladders.setdefault(test.upper(), set()).add(threshold)
            elif criterion.kind == "WORK_EXPERIENCE":
                work_ladder.add(criterion.min_years if criterion.min_years is not None else criterion.minimum_years)
    for test, values in score_ladders.items():
        current = profile.language_scores.get(test, 0)
        config = estimates.get("LANGUAGE_MIN", {})
        base, per_band = int(config.get("base_weeks", 8)), float(config.get("per_band_weeks", 4))
        changes.extend(({"language_test": test, "score": value}, base + ceil((value-current) * per_band)) for value in sorted(values) if value > current)
    current_work = profile.work_experience_years or 0
    weeks_per_year = int(estimates.get("WORK_EXPERIENCE", {}).get("weeks_per_year", 52))
    changes.extend(({"work_experience_years": value}, int((value-current_work)*weeks_per_year)) for value in sorted(work_ladder) if value > current_work)
    return changes


def classify_gaps(profile: Profile, catalog: list[Scholarship], today: date) -> list[dict]:
    gaps = []
    fixed_kinds = {"MAX_AGE", "MIN_AGE", "NATIONALITY", "FIELD"}
    for scholarship in catalog:
        result = evaluate(scholarship, profile, today)
        if result.overall.value == "CLOSED":
            continue
        by_id = {item.criterion_id: item for item in result.criteria}
        for criterion in scholarship.criteria:
            if not criterion.hard:
                continue
            evaluated = by_id[criterion.id]
            if evaluated.status.value not in {"NOT_MET", "UNKNOWN", "NOT_CHECKABLE"}:
                continue
            if evaluated.status.value in {"UNKNOWN", "NOT_CHECKABLE"}:
                gap_type = "CONFIRM"
            elif criterion.kind in fixed_kinds:
                gap_type = "FIXED"
                if criterion.kind == "MIN_AGE":
                    gap_type = "TIME_BOUND"
            elif criterion.kind == "MIN_GPA":
                degree = next((item for item in reversed(profile.degrees) if item.cgpa is not None), None)
                gap_type = "FIXABLE" if degree and not degree.completed else "FIXED"
            elif criterion.kind == "DEGREE_REQUIRED":
                gap_type = "TIME_BOUND" if any(not item.completed for item in profile.degrees) else "FIXED"
            elif criterion.kind == "WORK_EXPERIENCE":
                gap_type = "TIME_BOUND"
            else:
                gap_type = "FIXABLE"
            gaps.append({"scholarship_id": scholarship.id, "scholarship_name": scholarship.name, "criterion_id": criterion.id, "kind": criterion.kind, "status": evaluated.status.value, "gap_type": gap_type, "explanation": evaluated.reason, "source_quote": criterion.source_quote, "source_url": str(criterion.source_url)})
    return gaps


def build_actions(profile: Profile, catalog: list[Scholarship], today: date) -> list[GapAction]:
    before = {s.id for s in catalog if s.status == "ACTIVE" and evaluate(s, profile, today).overall.value in ("ELIGIBLE", "LIKELY")}
    actions = []
    for change, effort in candidate_changes(profile, catalog):
        unlocks = simulate(profile, change, catalog, today) - before
        if not unlocks:
            continue
        feasible, unknown = [], []
        for scholarship in catalog:
            if scholarship.id not in unlocks:
                continue
            if scholarship.deadline is None:
                unknown.append(scholarship.id)
            elif today + timedelta(weeks=effort, days=14) <= scholarship.deadline:
                feasible.append(scholarship.id)
        score = max(0.0, len(feasible) + 0.3 * (len(unlocks)-len(feasible)-len(unknown)) - 0.02*effort)
        actions.append(GapAction(change=change, unlocks=sorted(unlocks), feasible_unlocks=sorted(feasible), unknown_timing=sorted(unknown), effort_weeks=effort, priority_score=round(score, 2)))
    return sorted(actions, key=lambda action: action.priority_score, reverse=True)
