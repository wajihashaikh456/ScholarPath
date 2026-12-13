from datetime import date

from .evaluate import evaluate
from .models import Profile, Scholarship


def apply_change(profile: Profile, change: dict) -> Profile:
    data = profile.model_dump()
    if "language_test" in change:
        test = str(change["language_test"]).upper()
        data["language_scores"][test] = float(change["score"])
    elif "work_experience_years" in change:
        data["work_experience_years"] = float(change["work_experience_years"])
    elif "document" in change:
        data["documents"] = sorted(set(data["documents"] + [str(change["document"])]))
    else:
        raise ValueError("Unsupported what-if change")
    return Profile.model_validate(data)


def simulate(profile: Profile, change: dict, catalog: list[Scholarship], today: date) -> set[str]:
    changed = apply_change(profile, change)
    return {
        scholarship.id
        for scholarship in catalog
        if scholarship.status == "ACTIVE"
        and evaluate(scholarship, changed, today).overall.value in ("ELIGIBLE", "LIKELY")
    }
