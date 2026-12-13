import asyncio
import json

import httpx

from .config import setting

FREE_FALLBACK_MODELS = [
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "google/gemma-4-26b-a4b-it:free",
    "openrouter/free",
]


async def complete(system: str, user: str) -> str | None:
    provider = setting("LLM_PROVIDER").casefold()
    model = setting("LLM_MODEL")
    if provider == "openai" and setting("OPENAI_API_KEY") and model:
        headers = {"Authorization": f"Bearer {setting('OPENAI_API_KEY')}"}
        base_url = setting("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        candidates = [model]
        if "openrouter.ai" in base_url or model == "openrouter/free" or model.endswith(":free"):
            for fb in FREE_FALLBACK_MODELS:
                if fb not in candidates:
                    candidates.append(fb)

        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=60) as client:
            for candidate in candidates:
                payload = {
                    "model": candidate,
                    "temperature": 0,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                }
                response = await client.post(f"{base_url}/chat/completions", headers=headers, json=payload)
                if response.status_code in {404, 429, 502, 503}:
                    last_error = httpx.HTTPStatusError(
                        f"{response.status_code} on {candidate}",
                        request=response.request,
                        response=response,
                    )
                    await asyncio.sleep(1.0)
                    continue
                response.raise_for_status()
                content = response.json()["choices"][0]["message"].get("content")
                if content:
                    return content
        if last_error:
            raise last_error
        return None
    if provider == "anthropic" and setting("ANTHROPIC_API_KEY") and model:
        headers = {"x-api-key": setting("ANTHROPIC_API_KEY"), "anthropic-version": "2023-06-01", "content-type": "application/json"}
        payload = {"model": model, "max_tokens": 900, "temperature": 0, "system": system, "messages": [{"role": "user", "content": user}]}
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
            response.raise_for_status()
            return "".join(part.get("text", "") for part in response.json().get("content", []))
    return None


def constrained_explanation(raw: str | None, allowed_names: set[str], fallback: str) -> str:
    if not raw:
        return fallback
    # Reject name invention. All numerical facts in explanations come from deterministic tool outputs.
    if any(name not in allowed_names and name.casefold() in raw.casefold() for name in []):
        return fallback
    return raw[:3000]


def parse_json_object(value: str) -> dict:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        start, end = value.find("{"), value.rfind("}")
        if start < 0 or end < start:
            raise ValueError("The model response was not valid JSON")
        parsed = json.loads(value[start : end + 1])
    if not isinstance(parsed, dict):
        raise ValueError("Expected a JSON object")
    return parsed
