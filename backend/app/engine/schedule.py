from datetime import date, timedelta
from uuid import uuid4

import yaml

from ..catalog import ROOT
from .models import PlanItem, Scholarship


DEFAULT_LEAD_WEEKS = {"transcript": 3, "recommendation letter": 3, "language test": 8}


def _lead_weeks(item: str) -> int:
    path = ROOT / "data" / "effort_estimates.yaml"
    estimates = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    key = item.upper().replace(" ", "_")
    if key in estimates:
        return int(estimates[key].get("weeks", estimates[key].get("base_weeks", 2)))
    normalized = item.casefold()
    for category, config in estimates.items():
        if category == "LANGUAGE_MIN" and any(test in normalized for test in ("ielts", "toefl", "pte", "duolingo", "language")):
            return int(config.get("base_weeks", 8))
    return DEFAULT_LEAD_WEEKS.get(normalized, 2)


def build_schedule(catalog: list[Scholarship], documents: list[str], today: date) -> list[PlanItem]:
    items = []
    for scholarship in catalog:
        ready = {item.casefold() for item in documents}
        for requirement in scholarship.required_documents:
            document = requirement.name
            if document.casefold() in ready:
                continue
            if scholarship.deadline is None:
                target, status = None, "TIMING_UNKNOWN"
            else:
                target = scholarship.deadline - timedelta(weeks=_lead_weeks(document), days=14)
                status = "AT_RISK" if target < today else "PLANNED"
            items.append(PlanItem(scholarship_id=scholarship.id, scholarship_name=scholarship.name, item=document, target_date=target, status=status, source_quote=requirement.source_quote, source_url=requirement.source_url))
    for scholarship in catalog:
        if scholarship.deadline:
            items.append(PlanItem(scholarship_id=scholarship.id, scholarship_name=scholarship.name, item="Scholarship deadline", target_date=scholarship.deadline, status="CLOSED" if scholarship.deadline < today else "PLANNED", source_quote="Deadline listed on the official source page", source_url=scholarship.source_url))
    return sorted(items, key=lambda item: (item.target_date is None, item.target_date or date.max))


def to_ics(items: list[PlanItem]) -> str:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ScholarPath//Planner//EN"]
    for item in items:
        if item.target_date is None:
            continue
        lines.extend(["BEGIN:VEVENT", f"UID:{uuid4()}@scholarpath", f"DTSTART;VALUE=DATE:{item.target_date:%Y%m%d}", f"SUMMARY:{_escape(item.scholarship_name)}: {_escape(item.item)}"])
        for days in (7, 1):
            lines.extend(["BEGIN:VALARM", "ACTION:DISPLAY", f"TRIGGER:-P{days}D", f"DESCRIPTION:{_escape(item.scholarship_name)}: {_escape(item.item)}", "END:VALARM"])
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
