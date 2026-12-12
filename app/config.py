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
