from datetime import date

from .evaluate import evaluate_criterion
from .models import Profile, Scholarship


DIMENSIONS = ("academics", "language", "research", "experience", "leadership_service", "document_readiness")


def _dimension(kind: str, text: str = "") -> str | None:
    if kind in {"MIN_GPA", "DEGREE_REQUIRED", "FIELD"}:
        return "academics"
    if kind == "LANGUAGE_MIN":
        return "language"
    if kind == "WORK_EXPERIENCE":
        return "experience"
    content = text.casefold()
    if any(word in content for word in ("research", "publication", "thesis", "paper")):
        return "research"
    if any(word in content for word in ("leadership", "volunteer", "service", "award", "community")):
        return "leadership_service"
    return None


def strength_map(profile: Profile, catalog: list[Scholarship], today: date) -> list[dict]:
    demand: dict[str, set[str]] = {dimension: set() for dimension in DIMENSIONS}
    rows: dict[str, list[tuple[float, str, str]]] = {dimension: [] for dimension in DIMENSIONS}
    quotes: dict[str, list[dict[str, str]]] = {dimension: [] for dimension in DIMENSIONS}
    signals = {
        "research": min(1.0, profile.research_months / 12 * 0.5 + profile.publications * 0.5),
        "leadership_service": min(1.0, len(profile.leadership_roles) * 0.35 + profile.volunteering_months / 24 * 0.35 + len(profile.awards) * 0.3),
        "document_readiness": sum(profile.documents_ready.values()) / max(1, len(profile.documents_ready)) if profile.documents_ready else 0.0,
    }
    active_catalog = [item for item in catalog if item.status not in {"CLOSED", "STALE", "NEEDS_MANUAL"} and not (item.deadline and item.deadline < today)]
    for scholarship in active_catalog:
        if scholarship.status in {"CLOSED", "STALE", "NEEDS_MANUAL"} or (scholarship.deadline and scholarship.deadline < today):
            continue
        for criterion in scholarship.criteria:
            text = getattr(criterion, "statement", None) or getattr(criterion, "requirement", None) or criterion.kind
            dimension = _dimension(criterion.kind, text)
            if not dimension:
                continue
            demand[dimension].add(scholarship.id)
            result = evaluate_criterion(criterion, profile, today)
            level = signals[dimension] if not criterion.hard and dimension in signals else float(result.status.value == "MET")
            rows[dimension].append((level, scholarship.id, criterion.source_quote))
            quotes[dimension].append({"scholarship_id": scholarship.id, "quote": criterion.source_quote, "source_url": str(criterion.source_url)})
        if scholarship.required_documents:
            demand["document_readiness"].add(scholarship.id)
            ready = {value.casefold() for value in profile.documents}
            for requirement in scholarship.required_documents:
                met = profile.documents_ready.get(requirement.name, requirement.name.casefold() in ready)
                rows["document_readiness"].append((met, scholarship.id, requirement.source_quote))
                quotes["document_readiness"].append({"scholarship_id": scholarship.id, "quote": requirement.source_quote, "source_url": str(requirement.source_url)})
    total = max(1, len(active_catalog))
    result = []
    for dimension in DIMENSIONS:
        coverage = len(demand[dimension]) / total
        if dimension in signals and not rows[dimension]:
            level = signals[dimension]
        else:
            level = sum(signal for signal, _, _ in rows[dimension]) / len(rows[dimension]) if rows[dimension] else 0.0
        gap = coverage * (1 - level)
        result.append({"dimension": dimension, "demand": round(coverage, 3), "level": round(level, 3), "gap": round(gap, 3), "needs_attention": gap >= 0.25, "source_quotes": quotes[dimension]})
    return result
