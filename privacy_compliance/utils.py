"""Small shared helpers: identifiers, dates and text."""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime, timedelta, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    return utc_now().isoformat()


def generate_id(prefix: str) -> str:
    """Return a short unique id such as ``consent-3f9a1c2b8d4e``."""
    clean = re.sub(r"[^a-z0-9]+", "-", prefix.lower()).strip("-") or "id"
    return f"{clean}-{uuid.uuid4().hex[:12]}"


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "item"


def parse_date(value: str) -> date:
    """Parse an ISO date or datetime string into a ``date``."""
    text = value.strip()
    if "T" in text:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    return date.fromisoformat(text)


def add_days(start: date, days: int) -> date:
    return start + timedelta(days=days)


def days_between(start: date, end: date) -> int:
    return (end - start).days


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def chunked(items: list, size: int) -> list[list]:
    if size <= 0:
        raise ValueError("size must be positive")
    return [items[i:i + size] for i in range(0, len(items), size)]
