from pathlib import Path

import yaml

from .engine.models import Scholarship
from .config import local_today

ROOT = next((p for p in Path(__file__).resolve().parents if (p / "data" / "seed_sources.yaml").exists()), Path(__file__).resolve().parents[2])


def load_catalog() -> list[Scholarship]:
    path = ROOT / "data" / "seed_sources.yaml"
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    return [Scholarship.model_validate(item) for item in raw]


def load_verified_catalog() -> list[Scholarship]:
    """Return only explicitly reviewed official current-cycle entries for student features."""
    today = local_today()
    return [
        item
        for item in load_catalog()
        if item.status == "ACTIVE"
        and item.trust_level == "OFFICIAL"
        and item.cycle
        and item.verified_at
        and item.cycle_reviewed_at
        and (item.deadline is None or item.deadline >= today)
    ]
