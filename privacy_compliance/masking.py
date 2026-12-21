"""Masking, redaction, anonymization and pseudonymization helpers."""

from __future__ import annotations

import hashlib
import re

EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_PATTERN = re.compile(r"\+?\d[\d\s().-]{7,}\d")
CARD_PATTERN = re.compile(r"\b(?:\d[ -]?){13,19}\b")


def mask_email(email: str) -> str:
    text = str(email).strip()
    if "@" not in text:
        return "***"
    local, domain = text.split("@", 1)
    visible = local[:1]
    return f"{visible}***@{domain}"


def mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", str(phone))
    if len(digits) < 4:
        return "***"
    return "***" + digits[-4:]


def mask_name(name: str) -> str:
    parts = str(name).strip().split()
    if not parts:
        return "***"
    return " ".join(part[:1].upper() + "***" for part in parts)


def hash_identifier(value: str, salt: str = "privacy-platform") -> str:
    payload = f"{salt}:{value}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def pseudonymize(value: str, salt: str = "privacy-platform") -> str:
    return "psn-" + hash_identifier(value, salt)[:16]


def redact_text(text: str) -> str:
    result = EMAIL_PATTERN.sub("[email]", str(text))
    result = CARD_PATTERN.sub("[card]", result)
    result = PHONE_PATTERN.sub("[phone]", result)
    return result


def anonymize_record(record: dict, fields) -> dict:
    """Return a copy with the named fields removed or generalized."""
    result = dict(record)
    for field_name in fields:
        if field_name not in result:
            continue
        value = result[field_name]
        if isinstance(value, str) and "@" in value:
            result[field_name] = mask_email(value)
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            result[field_name] = None
        else:
            result[field_name] = "***"
    return result


def generalize_age(age: int) -> str:
    if age < 0:
        raise ValueError("age must not be negative")
    low = (age // 10) * 10
    return f"{low}-{low + 9}"
