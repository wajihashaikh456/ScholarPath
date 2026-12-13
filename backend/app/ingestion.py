import hashlib
import re
from urllib.parse import urlparse

import httpx
import yaml
from bs4 import BeautifulSoup

from .engine.models import Scholarship
from .catalog import ROOT
from .config import local_today


def official_domains() -> set[str]:
    raw = yaml.safe_load((ROOT / "data" / "official_domains.yaml").read_text(encoding="utf-8")) or []
    return {str(item["domain"]).casefold() for item in raw}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def validate_quotes(scholarship: Scholarship, page_text: str) -> None:
    normalized = normalize(page_text)
    for criterion in scholarship.criteria:
        if normalize(criterion.source_quote) not in normalized:
            raise ValueError(f"Criterion {criterion.id} source quote is absent from fetched page")
    for document in scholarship.required_documents:
        if normalize(document.source_quote) not in normalized:
            raise ValueError(f"Document {document.name} source quote is absent from fetched page")


async def fetch_official(url: str) -> tuple[str, str, str]:
    host = (urlparse(url).hostname or "").casefold()
    parsed = urlparse(url)
    if parsed.scheme != "https" or host not in official_domains():
        raise ValueError("Source domain is not in the reviewed official-domain allowlist")
    async with httpx.AsyncClient(timeout=20, follow_redirects=False, headers={"User-Agent": "ScholarPath/0.1 (scholarship source verification)"}) as client:
        response = await client.get(url)
        if 300 <= response.status_code < 400:
            raise ValueError("Redirects are not followed for official source pages")
        response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for node in soup(["script", "style", "noscript"]):
        node.decompose()
    content = " ".join(soup.stripped_strings)
    return content, hashlib.sha256(content.encode()).hexdigest(), local_today().isoformat()
