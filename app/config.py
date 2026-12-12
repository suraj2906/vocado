import os
from datetime import datetime, timedelta, timezone

DUBAI = timezone(timedelta(hours=4))  # UAE has no DST


def now() -> datetime:
    return datetime.now(DUBAI)


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def db_path() -> str:
    return env("VOCADO_DB", "vocado.db")


def model() -> str:
    return env("VOCADO_MODEL", "claude-haiku-5-5")


def company_tz(company: dict | None) -> timezone:
    """Company's timezone from settings.utc_offset_minutes (Dubai +240 by default, Mumbai +330)."""
    import json
    try:
        mins = int(json.loads((company or {}).get("settings") or "{}").get("utc_offset_minutes", 240))
    except (ValueError, TypeError):
        mins = 240
    return timezone(timedelta(minutes=mins))


def local_now(company: dict | None) -> datetime:
    return datetime.now(company_tz(company))
