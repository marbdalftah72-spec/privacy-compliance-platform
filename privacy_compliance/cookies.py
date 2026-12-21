"""Cookie register and banner configuration."""

from __future__ import annotations

from .errors import DuplicateError, NotFoundError
from .models import CookieRecord
from .utils import generate_id
from .validation import (
    require_nonempty_str, validate_choice, validate_positive_int,
)

COOKIE_CATEGORIES = (
    "strictly_necessary", "functional", "analytics", "marketing",
    "personalization",
)
CONSENT_REQUIRED_CATEGORIES = {
    "functional", "analytics", "marketing", "personalization"}


class CookieManager:
    def __init__(self):
        self._records: dict[str, dict] = {}

    def add(self, name, domain, category, duration_days=365,
            provider="") -> dict:
        clean_name = require_nonempty_str(name, "name")
        clean_domain = require_nonempty_str(domain, "domain").lower()
        for cookie in self._records.values():
            if (cookie["name"] == clean_name
                    and cookie["domain"] == clean_domain):
                raise DuplicateError(
                    f"cookie already registered: {clean_name} on {clean_domain}")
        record = CookieRecord(
            id=generate_id("cookie"),
            name=clean_name,
            domain=clean_domain,
            category=validate_choice(
                category, COOKIE_CATEGORIES, "category"),
            duration_days=validate_positive_int(
                duration_days, "duration_days", allow_zero=True),
            provider=provider or clean_domain,
        )
        self._records[record.id] = record.to_dict()
        return dict(self._records[record.id])

    def get(self, cookie_id: str) -> dict:
        if cookie_id not in self._records:
            raise NotFoundError(f"cookie not found: {cookie_id}")
        return dict(self._records[cookie_id])

    def list_all(self) -> list[dict]:
        return [dict(c) for c in self._records.values()]

    def list_by_category(self, category: str) -> list[dict]:
        validate_choice(category, COOKIE_CATEGORIES, "category")
        return [c for c in self.list_all() if c["category"] == category]

    def consent_required(self, cookie_id: str) -> bool:
        return self.get(cookie_id)["category"] in CONSENT_REQUIRED_CATEGORIES

    def categories_in_use(self) -> list[str]:
        return sorted({c["category"] for c in self._records.values()})

    def banner_config(self) -> dict:
        categories = []
        for category in COOKIE_CATEGORIES:
            cookies = self.list_by_category(category)
            if not cookies:
                continue
            categories.append({
                "category": category,
                "consent_required": category in CONSENT_REQUIRED_CATEGORIES,
                "default_enabled": category == "strictly_necessary",
                "cookie_count": len(cookies),
                "cookies": [c["name"] for c in cookies],
            })
        return {
            "banner_required": any(
                c["consent_required"] for c in categories),
            "categories": categories,
            "total_cookies": len(self._records),
        }

    def export_state(self) -> list[dict]:
        return [dict(c) for c in self._records.values()]

    def import_state(self, records) -> None:
        self._records = {r["id"]: dict(r) for r in records}
