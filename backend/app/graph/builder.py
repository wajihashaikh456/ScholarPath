from datetime import date
import re
from typing import Literal

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from ..engine.evaluate import evaluate
from ..engine.gaps import build_actions
from ..engine.models import Profile, Scholarship
from ..engine.schedule import build_schedule
from ..llm import complete, parse_json_object
from ..config import local_today
from .state import ScholarState


def classify(message: str) -> str:
    text = message.casefold()
    if any(word in text for word in ("essay", "sop", "statement of purpose")):
        return "sop"
    if any(word in text for word in ("calendar", "deadline", "plan", "planner", "documents")):
        return "planner"
    if any(word in text for word in ("improve", "gap", "what if", "what-if", "strength")):
        return "gap"
    if any(word in text for word in ("scholarship", "match", "eligible", "qualify", "funding")):
        return "eligibility"
    return "profile"


async def _supervisor(state: ScholarState, catalog: list[Scholarship]) -> dict:
    intent = state.get("intent") or classify(state.get("message", ""))
    try:
        raw = await complete(
            "Route the student's request. Return only JSON with one intent field, exactly one of profile, eligibility, gap, planner, sop. Do not answer the request.",
            state.get("message", "")[:1000],
        )
        candidate = parse_json_object(raw).get("intent") if raw else None
        if candidate in {"profile", "eligibility", "gap", "planner", "sop"}:
            intent = candidate
    except Exception:
        pass
    profile = Profile.model_validate(state.get("profile", {}))
    required = []
    if intent in {"eligibility", "gap", "planner"}:
        if not profile.nationality:
            required.append({"key": "nationality", "question": "What is your nationality?"})
        if not profile.degrees:
            required.append({"key": "degrees", "question": "What is your current or most recent degree level?"})
        criteria = [criterion for item in catalog if item.status == "ACTIVE" for criterion in item.criteria if criterion.hard]
        if any(c.kind in {"MIN_AGE", "MAX_AGE"} for c in criteria) and profile.age is None and profile.date_of_birth is None:
            required.append({"key": "age", "question": "How old are you? Enter your age in years."})
        if any(c.kind == "LANGUAGE_MIN" for c in criteria) and not profile.language_scores and not profile.language_tests:
            required.append({"key": "language_scores", "question": "Which language test scores do you have? Enter a test and score, such as IELTS 7.0."})
        if any(c.kind == "WORK_EXPERIENCE" for c in criteria) and profile.work_experience_years is None:
            required.append({"key": "work_experience_years", "question": "How many years of relevant work experience do you have? Enter 0 if none."})
        if any(c.kind == "MIN_GPA" for c in criteria) and not any(d.cgpa is not None and d.cgpa_scale for d in profile.degrees):
            required.append({"key": "cgpa_record", "question": "What is your CGPA and its stated scale? Enter both, for example 3.5/4.0."})
    next_agent = "human_question" if required else {
        "profile": "profile_agent", "eligibility": "eligibility_agent", "gap": "gap_agent", "planner": "planner_agent", "sop": "sop_agent"
    }[intent]
    return {"intent": intent, "next_agent": next_agent, "pending_questions": required}


def _route(state: ScholarState) -> Literal["profile_agent", "eligibility_agent", "gap_agent", "planner_agent", "sop_agent", "human_question", "__end__"]:
    return state.get("next_agent", END)  # type: ignore[return-value]


def _questions(state: ScholarState) -> dict:
    responses = interrupt({"type": "questions", "questions": state.get("pending_questions", [])})
    profile = dict(state.get("profile", {}))
    answers = responses if isinstance(responses, dict) else {}
    for key, value in answers.items():
        if key == "cgpa_record" and isinstance(value, str):
            match = re.search(r"(\d+(?:\.\d+)?)\s*[/ ]\s*(\d+(?:\.\d+)?)", value)
            if match:
                degrees = profile.setdefault("degrees", [{"level": "unspecified", "completed": False}])
                degrees[-1]["cgpa"] = float(match.group(1))
                degrees[-1]["cgpa_scale"] = match.group(2)
        elif key == "language_scores" and isinstance(value, str):
            scores = dict(profile.get("language_scores", {}))
            for test, score in re.findall(r"([A-Za-z][A-Za-z0-9_-]*)\s*[:= ]\s*(\d+(?:\.\d+)?)", value):
                scores[test.upper()] = float(score)
            profile["language_scores"] = scores
        elif key == "age" and isinstance(value, str):
            try:
                profile[key] = int(value)
            except ValueError:
                continue
        elif key == "work_experience_years" and isinstance(value, str):
            try:
                profile[key] = float(value)
            except ValueError:
                continue
        elif key == "degrees" and isinstance(value, str):
            profile[key] = [{"level": value, "completed": False}]
        else:
            profile[key] = value
    return {"profile": profile, "pending_questions": []}


def _profile(state: ScholarState) -> dict:
    p = Profile.model_validate(state.get("profile", {}))
    summary = f"Profile has {len(p.degrees)} education record(s), {len(p.language_scores)} language score(s), and {p.work_experience_years or 0:g} years of work experience."
    return {"answer": summary, "output": {"profile": p.model_dump(mode="json")}}


def _eligibility(state: ScholarState, catalog: list[Scholarship]) -> dict:
    p = Profile.model_validate(state.get("profile", {}))
    results = [evaluate(s, p, local_today()) for s in catalog]
    results.sort(key=lambda r: {"ELIGIBLE": 0, "LIKELY": 1, "NOT_ELIGIBLE": 2, "CLOSED": 3}[r.overall.value])
    counts = {status: sum(result.overall.value == status for result in results) for status in ("ELIGIBLE", "LIKELY", "NOT_ELIGIBLE", "CLOSED")}
    answer = "No verified programs are in the catalog yet." if not results else f"Catalog results: {counts['ELIGIBLE']} eligible, {counts['LIKELY']} likely, {counts['NOT_ELIGIBLE']} not eligible, and {counts['CLOSED']} closed. Each requirement links to its source."
    return {"answer": answer, "output": {"matches": [result.model_dump(mode="json") for result in results]}}


def _gap(state: ScholarState, catalog: list[Scholarship]) -> dict:
    p = Profile.model_validate(state.get("profile", {}))
    actions = build_actions(p, catalog, local_today())
    return {"answer": f"I found {len(actions)} profile improvements with potential to unlock additional matches.", "output": {"actions": [action.model_dump(mode="json") for action in actions]}}


def _planner(state: ScholarState, catalog: list[Scholarship]) -> dict:
    p = Profile.model_validate(state.get("profile", {}))
    items = build_schedule(catalog, p.documents, local_today())
    return {"answer": f"Your planner has {len(items)} scholarship and document dates. Deadlines not stated by a source remain unknown.", "output": {"items": [item.model_dump(mode="json") for item in items]}}


def _sop(state: ScholarState) -> dict:
    return {"answer": "SOP review needs a draft and a scholarship rubric. Open Essay review to submit a draft; word-count checks are deterministic.", "output": {"rubric": []}}


def build_graph(checkpointer, catalog_provider):
    graph = StateGraph(ScholarState)
    async def supervisor_node(state: ScholarState) -> dict:
        return await _supervisor(state, catalog_provider())

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("human_question", _questions)
    graph.add_node("profile_agent", _profile)
    graph.add_node("eligibility_agent", lambda state: _eligibility(state, catalog_provider()))
    graph.add_node("gap_agent", lambda state: _gap(state, catalog_provider()))
    graph.add_node("planner_agent", lambda state: _planner(state, catalog_provider()))
    graph.add_node("sop_agent", _sop)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", _route)
    for agent in ("human_question", "profile_agent", "eligibility_agent", "gap_agent", "planner_agent", "sop_agent"):
        graph.add_edge(agent, END)
    return graph.compile(checkpointer=checkpointer)
