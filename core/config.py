"""Validated runtime configuration for the authorized monitoring prototype."""

from dataclasses import dataclass
import os
from pathlib import Path


def _parse_ids(name: str, *, allow_negative: bool = True) -> frozenset[int]:
    raw = os.environ.get(name, "").strip()
    if not raw:
        raise ValueError(f"{name} must contain one or more comma-separated Telegram IDs")
    result: set[int] = set()
    for item in raw.split(","):
        item = item.strip()
        try:
            value = int(item)
        except ValueError as exc:
            raise ValueError(f"{name} must contain numeric Telegram IDs") from exc
        if value == 0 or (allow_negative and value > -1) or (not allow_negative and value < 1):
            raise ValueError(f"{name} contains an invalid Telegram ID")
        result.add(value)
    if not result:
        raise ValueError(f"{name} must not be empty")
    return frozenset(result)


def _required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


@dataclass(frozen=True)
class Settings:
    controller_token: str
    observer_token: str
    analyzer_token: str
    alert_chat_id: int
    operator_ids: frozenset[int]
    allowed_chat_ids: frozenset[int]
    database_path: Path
    retention_days: int

    @classmethod
    def from_env(cls) -> "Settings":
        try:
            alert_chat_id = int(_required("ALERT_CHAT_ID"))
            retention_days = int(os.environ.get("RETENTION_DAYS", "30"))
        except ValueError as exc:
            raise ValueError("ALERT_CHAT_ID and RETENTION_DAYS must be integers") from exc
        if alert_chat_id == 0:
            raise ValueError("ALERT_CHAT_ID must be a non-zero Telegram chat ID")
        if not 1 <= retention_days <= 3650:
            raise ValueError("RETENTION_DAYS must be between 1 and 3650")

        tokens = (
            _required("CONTROLLER_BOT_TOKEN"),
            _required("OBSERVER_BOT_TOKEN"),
            _required("ANALYZER_BOT_TOKEN"),
        )
        if len(set(tokens)) != len(tokens):
            raise ValueError("Each bot must use a separate Telegram bot token")

        database_path = Path(os.environ.get("DATABASE_PATH", "data/monitor.sqlite3")).expanduser()
        return cls(
            controller_token=tokens[0],
            observer_token=tokens[1],
            analyzer_token=tokens[2],
            alert_chat_id=alert_chat_id,
            operator_ids=_parse_ids("OPERATOR_IDS", allow_negative=False),
            allowed_chat_ids=_parse_ids("ALLOWED_CHAT_IDS", allow_negative=True),
            database_path=database_path,
            retention_days=retention_days,
        )
