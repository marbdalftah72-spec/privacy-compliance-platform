"""Input validation helpers shared by every manager."""

from __future__ import annotations

import re
from datetime import date

from .errors import ValidationError
from .utils import parse_date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")


def require_nonempty_str(value, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be a non-empty string")
    return value.strip()


def validate_email(value: str, field: str = "email") -> str:
    text = require_nonempty_str(value, field)
    if not EMAIL_RE.match(text):
        raise ValidationError(f"{field} is not a valid email address")
    return text.lower()


def validate_choice(value: str, choices, field: str) -> str:
    text = require_nonempty_str(value, field).lower()
    allowed = {str(c).lower() for c in choices}
    if text not in allowed:
        raise ValidationError(
            f"{field} must be one of {sorted(allowed)}, got {value!r}")
    return text


def validate_positive_int(value, field: str, *, allow_zero: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} must be an integer")
    if value < 0 or (value == 0 and not allow_zero):
        raise ValidationError(f"{field} must be positive")
    return value


def validate_country_code(value: str, field: str = "country") -> str:
    text = require_nonempty_str(value, field).upper()
    if not COUNTRY_RE.match(text):
        raise ValidationError(f"{field} must be a two-letter country code")
    return text


def validate_date_string(value: str, field: str = "date") -> date:
    text = require_nonempty_str(value, field)
    try:
        return parse_date(text)
    except ValueError as exc:
        raise ValidationError(f"{field} must be an ISO date") from exc


def validate_url(value: str, field: str = "url") -> str:
    text = require_nonempty_str(value, field)
    if not (text.startswith("https://") or text.startswith("http://")):
        raise ValidationError(f"{field} must start with http:// or https://")
    if "." not in text.split("://", 1)[1]:
        raise ValidationError(f"{field} must contain a host name")
    return text


def sanitize_text(value: str, max_length: int = 2000) -> str:
    text = " ".join(str(value).split())
    return text[:max_length]


def validate_string_list(value, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        raise ValidationError(f"{field} must be a list of strings")
    result = []
    for item in value:
        result.append(require_nonempty_str(item, field))
    return result
