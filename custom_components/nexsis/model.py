"""Strict, minimal read-only snapshot and Android notification parsing."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urlsplit

from .const import PACKAGE


class SnapshotError(ValueError):
    """Invalid or stale snapshot."""


def validate_url(value: str) -> str:
    """Only permit explicit HTTPS endpoints without embedded credentials."""
    if not isinstance(value, str) or any(c.isspace() for c in value):
        raise SnapshotError("invalid_url")
    try:
        parts = urlsplit(value)
        if (parts.scheme != "https" or not parts.hostname or parts.username
                or parts.password or parts.fragment or parts.query):
            raise SnapshotError("invalid_url")
        _ = parts.port
    except ValueError:
        raise SnapshotError("invalid_url") from None
    return value


def aware_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise SnapshotError("invalid_timestamp")
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None or result.utcoffset() is None:
            raise ValueError
        return result.astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise SnapshotError("invalid_timestamp") from None


def text(value: Any, *, required: bool = False) -> str | None:
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise SnapshotError("invalid_text")
    return value.strip()


def count(value: Any, *, required: bool = False) -> int | None:
    if value is None and not required:
        return None
    if type(value) is not int or not 0 <= value <= 1000000:
        raise SnapshotError("invalid_count")
    return value


@dataclass(frozen=True)
class Snapshot:
    observed_at: datetime
    label: str
    code: str | None
    next_label: str | None
    next_code: str | None
    next_change: datetime | None
    available_personnel: int | None
    active_intervention_count: int


def parse_snapshot(value: Any, now: datetime | None = None) -> Snapshot:
    if not isinstance(value, dict) or not isinstance(value.get("status"), dict):
        raise SnapshotError("invalid_schema")
    observed = aware_time(value.get("observed_at"))
    now = now or datetime.now(timezone.utc)
    if observed < now - timedelta(minutes=10) or observed > now + timedelta(minutes=1):
        raise SnapshotError("stale_snapshot")
    status = value["status"]
    return Snapshot(
        observed_at=observed,
        label=text(status.get("label"), required=True),
        code=text(status.get("code")),
        next_label=text(status.get("next_label")),
        next_code=text(status.get("next_code")),
        next_change=aware_time(status["next_change"]) if status.get("next_change") is not None else None,
        available_personnel=count(status.get("available_personnel")),
        active_intervention_count=count(value.get("active_intervention_count"), required=True),
    )


def notification_time(attrs: dict, now: datetime | None = None) -> datetime | None:
    """Use only the official package name and Android epoch-millisecond timestamp."""
    if attrs.get("package") != PACKAGE:
        return None
    raw = attrs.get("post_time")
    if type(raw) not in (int, float, str):
        return None
    try:
        result = datetime.fromtimestamp(float(raw) / 1000, tz=timezone.utc)
    except (ValueError, TypeError, OSError, OverflowError):
        return None
    now = now or datetime.now(timezone.utc)
    if result < datetime(2020, 1, 1, tzinfo=timezone.utc) or result > now + timedelta(minutes=5):
        return None
    return result
