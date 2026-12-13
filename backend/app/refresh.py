from datetime import date

import yaml

from .catalog import ROOT, load_catalog
from .engine.models import Scholarship
from .ingestion import fetch_official, validate_quotes
from .config import local_today


async def refresh_catalog() -> dict:
    catalog = load_catalog()
    hashes_path = ROOT / "data" / "source_hashes.yaml"
    hashes = yaml.safe_load(hashes_path.read_text(encoding="utf-8")) if hashes_path.exists() else {}
    hashes = hashes or {}
    outcomes = {"unchanged": 0, "changed": 0, "failed": 0}
    refreshed: list[Scholarship] = []
    for scholarship in catalog:
        key = str(scholarship.source_url)
        try:
            page_text, content_hash, fetched_at = await fetch_official(key)
            try:
                validate_quotes(scholarship, page_text)
            except ValueError:
                scholarship.status = "NEEDS_MANUAL"
                outcomes["changed"] += 1
            else:
                old_hash = hashes.get(key)
                if old_hash and old_hash != content_hash:
                    scholarship.status = "NEEDS_MANUAL"
                    outcomes["changed"] += 1
                elif (
                    scholarship.cycle
                    and scholarship.cycle_reviewed_at
                    and scholarship.trust_level == "OFFICIAL"
                    and scholarship.criteria
                    and not any(item.needs_review or item.confidence < 0.7 for item in scholarship.criteria)
                    and not any(item.needs_review or item.confidence < 0.7 for item in scholarship.required_documents)
                ):
                    scholarship.status = "ACTIVE"
                    scholarship.verified_at = date.fromisoformat(fetched_at)
                    hashes[key] = content_hash
                    outcomes["unchanged"] += 1
                else:
                    scholarship.status = "NEEDS_MANUAL"
                    outcomes["changed"] += 1
        except Exception:
            scholarship.status = "STALE"
            outcomes["failed"] += 1
        refreshed.append(scholarship)
    (ROOT / "data" / "seed_sources.yaml").write_text(
        yaml.safe_dump([item.model_dump(mode="json") for item in refreshed], sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    hashes_path.write_text(yaml.safe_dump(hashes, sort_keys=True), encoding="utf-8")
    return outcomes
