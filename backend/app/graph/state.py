from typing import Any, TypedDict


class ScholarState(TypedDict, total=False):
    thread_id: str
    message: str
    intent: str
    next_agent: str
    profile: dict[str, Any]
    output: dict[str, Any]
    answer: str
    pending_questions: list[dict[str, str]]
    agent_events: list[dict[str, str]]
