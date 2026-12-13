from datetime import date

from .models import (
    Criterion,
    CriterionResult,
    CriterionStatus as Status,
    DegreeRequired,
    FieldRule,
    FreeText,
    LanguageMin,
    MaxAge,
    MinAge,
    MinGpa,
    Nationality,
    OverallStatus,
    Profile,
    Scholarship,
    WorkExperience,
    MatchResult,
)


_COUNTRY_ALIASES = {
    "afghan": "afghanistan",
    "american": "united states",
    "usa": "united states",
    "us": "united states",
    "u.s.": "united states",
    "u.s.a.": "united states",
    "australian": "australia",
    "austrian": "austria",
    "bangladeshi": "bangladesh",
    "belgian": "belgium",
    "brazilian": "brazil",
    "british": "united kingdom",
    "uk": "united kingdom",
    "u.k.": "united kingdom",
    "english": "united kingdom",
    "canadian": "canada",
    "chinese": "china",
    "prc": "china",
    "dutch": "netherlands",
    "egyptian": "egypt",
    "emirati": "united arab emirates",
    "uae": "united arab emirates",
    "french": "france",
    "german": "germany",
    "ghanaian": "ghana",
    "indian": "india",
    "indonesian": "indonesia",
    "iranian": "iran",
    "iraqi": "iraq",
    "irish": "ireland",
    "italian": "italy",
    "japanese": "japan",
    "jordanian": "jordan",
    "kenyan": "kenya",
    "korean": "south korea",
    "south korean": "south korea",
    "malaysian": "malaysia",
    "mexican": "mexico",
    "moroccan": "morocco",
    "nepali": "nepal",
    "nepalese": "nepal",
    "new zealander": "new zealand",
    "nigerian": "nigeria",
    "norwegian": "norway",
    "pakistani": "pakistan",
    "palestinian": "palestine",
    "filipino": "philippines",
    "polish": "poland",
    "portuguese": "portugal",
    "qatari": "qatar",
    "russian": "russia",
    "saudi": "saudi arabia",
    "saudi arabian": "saudi arabia",
    "singaporean": "singapore",
    "south african": "south africa",
    "spanish": "spain",
    "sri lankan": "sri lanka",
    "swedish": "sweden",
    "swiss": "switzerland",
    "syrian": "syria",
    "taiwanese": "taiwan",
    "thai": "thailand",
    "tunisian": "tunisia",
    "turkish": "turkey",
    "turkiye": "turkey",
    "ugandan": "uganda",
    "ukrainian": "ukraine",
    "vietnamese": "vietnam",
}


def _norm_country(raw: str) -> str:
    cleaned = " ".join(raw.strip().casefold().split())
    return _COUNTRY_ALIASES.get(cleaned, cleaned)


def evaluate_criterion(criterion: Criterion, profile: Profile, today: date) -> CriterionResult:
    value: str | float | int | None = None
    reason: str
    status: Status

    if criterion.confidence < 0.7 or criterion.needs_review:
        status, reason = Status.UNKNOWN, "This extracted rule needs human review"
    elif isinstance(criterion, MinGpa):
        degrees = [d for d in profile.degrees if d.cgpa is not None and d.cgpa_scale is not None]
        if not degrees:
            status, reason = Status.UNKNOWN, "CGPA and its scale are required"
        else:
            candidates = [d for d in degrees if str(d.cgpa_scale).casefold() == str(criterion.scale).casefold()]
            if criterion.applies_to == "last_degree":
                latest = degrees[-1]
                candidates = [d for d in candidates if d is latest]
            if not candidates:
                degree = degrees[-1]
                status, reason = Status.UNKNOWN, "CGPA scale differs; no source-stated conversion was applied"
                value = f"{degree.cgpa}/{degree.cgpa_scale}"
            else:
                value = max(d.cgpa for d in candidates) if criterion.applies_to == "any_degree" else candidates[-1].cgpa
                status = Status.MET if value >= criterion.minimum else Status.NOT_MET
                reason = f"CGPA is {value}; minimum is {criterion.minimum} on the same scale"
    elif isinstance(criterion, MinAge):
        value = profile.age if profile.age is not None else _age(profile.date_of_birth, today)
        status, reason = _threshold(value, criterion.minimum, "at least", lambda x: x >= criterion.minimum)
    elif isinstance(criterion, MaxAge):
        value = profile.age if profile.age is not None else _age(profile.date_of_birth, today)
        status, reason = _threshold(value, criterion.maximum, "at most", lambda x: x <= criterion.maximum)
    elif isinstance(criterion, Nationality):
        value = profile.nationality
        if value is None:
            status, reason = Status.UNKNOWN, "Nationality is missing"
        else:
            norm_val = _norm_country(value)
            allowed = {_norm_country(x) for x in criterion.allowed}
            excluded = {_norm_country(x) for x in criterion.excluded}
            status = Status.NOT_MET if norm_val in excluded else (Status.MET if not allowed or norm_val in allowed else Status.NOT_MET)
            reason = "Nationality is allowed" if status == Status.MET else "Nationality is not in the allowed list"
    elif isinstance(criterion, DegreeRequired):
        matching = [d for d in profile.degrees if _same_degree(d.level, criterion.level)]
        status = Status.MET if any(d.completed for d in matching) or (criterion.final_year_ok and matching) else Status.NOT_MET if profile.degrees else Status.UNKNOWN
        value = ", ".join(d.level for d in profile.degrees) or None
        reason = "Required degree level found" if status == Status.MET else "Required degree level is missing"
    elif isinstance(criterion, FieldRule):
        value = next((d.field for d in reversed(profile.degrees) if d.field), None)
        if value is None:
            status, reason = Status.UNKNOWN, "Field of study is missing"
        else:
            allowed = {item.casefold() for item in criterion.allowed}
            status = Status.MET if any(term in value.casefold() or value.casefold() in term for term in allowed) else Status.NOT_MET
            reason = "Field matches the stated list" if status == Status.MET else "Field does not match the stated list"
    elif isinstance(criterion, LanguageMin):
        minima = {key.upper(): minimum for key, minimum in criterion.min_by_test.items()}
        if criterion.test and criterion.minimum is not None:
            minima[criterion.test.upper()] = criterion.minimum
        if not minima:
            status, reason = Status.NOT_CHECKABLE, "Language threshold is not structured"
        else:
            attempts = [(test.upper(), score, None, {}) for test, score in profile.language_scores.items()]
            attempts.extend((item.test.upper(), item.overall, item.taken_on, item.sections) for item in profile.language_tests)
            relevant = [(test, score, taken, sections) for test, score, taken, sections in attempts if test in minima and score is not None]
            if not relevant:
                status, reason = Status.UNKNOWN, "No score for an accepted language test is recorded"
            else:
                eligible, uncertain, expired, failed = [], False, False, []
                for test, score, taken, sections in relevant:
                    if criterion.validity_years and taken and (today - taken).days > criterion.validity_years * 365:
                        expired = True
                        continue
                    if score < minima[test]:
                        failed.append((test, score))
                        continue
                    if criterion.min_section is not None:
                        if not sections:
                            uncertain = True
                            continue
                        if min(sections.values()) < criterion.min_section:
                            failed.append((test, score))
                            continue
                    eligible.append((test, score))
                if eligible:
                    test, value = eligible[0]
                    status, reason = Status.MET, f"{test} score is {value} and satisfies the stated threshold"
                elif uncertain:
                    status, reason = Status.UNKNOWN, "Section scores are needed to check the stated minimum"
                elif expired:
                    status, reason = Status.NOT_MET, "The recorded language score is outside the stated validity period"
                else:
                    test, value = failed[0]
                    status, reason = Status.NOT_MET, f"{test} score is {value}; it does not meet the stated threshold"
    elif isinstance(criterion, WorkExperience):
        value = profile.work_experience_years
        threshold = criterion.min_years if criterion.min_years is not None else criterion.minimum_years
        status, reason = _threshold(value, threshold, "at least", lambda x: x >= threshold)
    elif isinstance(criterion, FreeText):
        status, reason = Status.NOT_CHECKABLE, criterion.statement or criterion.requirement or "This requirement needs manual review"
    else:
        status, reason = Status.NOT_CHECKABLE, "Unsupported criterion kind"

    return CriterionResult(
        criterion_id=criterion.id,
        kind=criterion.kind,
        status=status,
        student_value=value,
        reason=reason,
        source_quote=criterion.source_quote,
        source_url=criterion.source_url,
    )


def _threshold(value, threshold, phrase, compare):
    if value is None:
        return Status.UNKNOWN, "Required profile information is missing"
    passed = compare(value)
    return (Status.MET if passed else Status.NOT_MET), f"Value {value}; requirement is {phrase} {threshold}"


def _age(birth_date: date | None, today: date) -> int | None:
    if birth_date is None:
        return None
    return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))


def _same_degree(student_level: str, required_level: str) -> bool:
    aliases = {
        "bachelors": {"bachelor", "bachelors", "bachelor's", "bs", "ba", "bsc"},
        "masters": {"master", "masters", "master's", "ms", "ma", "msc"},
        "mphil": {"mphil", "m.phil"},
        "phd": {"phd", "ph.d", "doctorate"},
        "intermediate": {"intermediate", "high school", "a-level", "12th"},
    }
    def normalize(value: str) -> str:
        cleaned = " ".join(value.casefold().replace("degree", "").split())
        for group, terms in aliases.items():
            if cleaned in terms:
                return group
        return cleaned
    return normalize(student_level) == normalize(required_level)


def evaluate(scholarship: Scholarship, profile: Profile, today: date) -> MatchResult:
    results = [evaluate_criterion(c, profile, today) for c in scholarship.criteria]
    hard = [result for result, criterion in zip(results, scholarship.criteria) if criterion.hard]
    if scholarship.status == "CLOSED" or (scholarship.deadline is not None and scholarship.deadline < today):
        overall = OverallStatus.CLOSED
    elif scholarship.status in ("STALE", "NEEDS_MANUAL") or not scholarship.criteria:
        overall = OverallStatus.LIKELY
    elif any(result.status == Status.NOT_MET for result in hard):
        overall = OverallStatus.NOT_ELIGIBLE
    elif any(result.status in (Status.UNKNOWN, Status.NOT_CHECKABLE) for result in hard):
        overall = OverallStatus.LIKELY
    else:
        overall = OverallStatus.ELIGIBLE
    return MatchResult(
        scholarship_id=scholarship.id,
        scholarship_name=scholarship.name,
        overall=overall,
        deadline=scholarship.deadline,
        verified_at=scholarship.verified_at,
        catalog_status=scholarship.status,
        trust_level=scholarship.trust_level,
        fee_warning=scholarship.fee_warning,
        trust_notes=scholarship.trust_notes,
        criteria=results,
    )
