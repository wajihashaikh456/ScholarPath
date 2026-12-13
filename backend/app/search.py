from urllib.parse import urlparse

import httpx

from .config import setting
from .ingestion import official_domains


async def search_sources(query: str) -> list[dict]:
    provider = setting("SEARCH_PROVIDER").casefold()
    if provider == "tavily" and setting("TAVILY_API_KEY"):
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                headers={"Authorization": f"Bearer {setting('TAVILY_API_KEY')}"},
                json={"query": query, "max_results": 10, "search_depth": "basic", "include_answer": False},
            )
            response.raise_for_status()
            raw = response.json().get("results", [])
    elif provider == "brave" and setting("BRAVE_API_KEY"):
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                params={"q": query, "count": 10, "search_lang": "en"},
                headers={"X-Subscription-Token": setting("BRAVE_API_KEY"), "Accept": "application/json"},
            )
            response.raise_for_status()
            raw = response.json().get("web", {}).get("results", [])
    else:
        raise RuntimeError("Configure SEARCH_PROVIDER and its API key to use live discovery")
    reviewed = official_domains()
    results = []
    for item in raw:
        url = str(item.get("url", ""))
        domain = (urlparse(url).hostname or "").casefold()
        results.append({
            "title": item.get("title", ""),
            "url": url,
            "snippet": item.get("content", item.get("description", "")),
            "official_domain_reviewed": domain in reviewed,
            "needs_admin_review": True,
        })
    return results
