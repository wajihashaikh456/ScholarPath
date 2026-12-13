import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

ROOT = next((p for p in Path(__file__).resolve().parents if (p / "data" / "seed_sources.yaml").exists()), Path(__file__).resolve().parents[2])
load_dotenv(ROOT / ".env", override=False)


def setting(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def configured_llm() -> bool:
    provider = setting("LLM_PROVIDER").casefold()
    if provider == "openai":
        return bool(setting("OPENAI_API_KEY") and setting("LLM_MODEL"))
    if provider == "anthropic":
        return bool(setting("ANTHROPIC_API_KEY") and setting("LLM_MODEL"))
    return False


def local_today():
    timezone = setting("TIMEZONE", "Asia/Karachi")
    return datetime.now(ZoneInfo(timezone)).date()
