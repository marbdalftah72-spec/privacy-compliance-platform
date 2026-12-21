"""Vendor and data processor register."""

from __future__ import annotations

from .errors import DuplicateError, NotFoundError
from .models import Vendor
from .utils import generate_id
from .validation import (
    require_nonempty_str, validate_choice, validate_country_code,
    validate_string_list,
)

RISK_LEVELS = ("low", "medium", "high")
# Simplified transfer-risk hints for planning only.
HIGH_RISK_COUNTRIES = {"CN", "RU", "KP", "IR"}


class VendorManager:
    def __init__(self):
        self._records: dict[str, dict] = {}

    def add(self, name, service, country, dpa_signed=False,
            risk_level="medium", categories=None) -> dict:
        clean_name = require_nonempty_str(name, "name")
        for vendor in self._records.values():
            if vendor["name"].lower() == clean_name.lower():
                raise DuplicateError(f"vendor already exists: {clean_name}")
        record = Vendor(
            id=generate_id("vendor"),
            name=clean_name,
            service=require_nonempty_str(service, "service"),
            country=validate_country_code(country),
            dpa_signed=bool(dpa_signed),
            risk_level=validate_choice(risk_level, RISK_LEVELS, "risk_level"),
            categories=validate_string_list(categories, "categories"),
        )
        self._records[record.id] = record.to_dict()
        return dict(self._records[record.id])

    def get(self, vendor_id: str) -> dict:
        if vendor_id not in self._records:
            raise NotFoundError(f"vendor not found: {vendor_id}")
        return dict(self._records[vendor_id])

    def find_by_name(self, name: str) -> dict | None:
        for vendor in self._records.values():
            if vendor["name"].lower() == name.strip().lower():
                return dict(vendor)
        return None

    def set_dpa_signed(self, vendor_id: str, signed: bool = True) -> dict:
        record = self.get(vendor_id)
        record["dpa_signed"] = bool(signed)
        self._records[vendor_id] = record
        return dict(record)

    def list_all(self) -> list[dict]:
        return [dict(v) for v in self._records.values()]

    def list_without_dpa(self) -> list[dict]:
        return [v for v in self.list_all() if not v["dpa_signed"]]

    def assess_risk(self, vendor_id: str) -> dict:
        vendor = self.get(vendor_id)
        score = {"low": 10, "medium": 40, "high": 75}[vendor["risk_level"]]
        findings = []
        if not vendor["dpa_signed"]:
            score += 20
            findings.append("no data processing agreement on file")
        if vendor["country"] in HIGH_RISK_COUNTRIES:
            score += 15
            findings.append("cross-border transfer needs review")
        if any(c in ("health", "financial", "credentials")
               for c in vendor["categories"]):
            score += 10
            findings.append("processes sensitive categories")
        score = min(score, 100)
        band = "high" if score >= 70 else "medium" if score >= 40 else "low"
        return {"vendor_id": vendor_id, "score": score, "band": band,
                "findings": findings}

    def export_state(self) -> list[dict]:
        return [dict(v) for v in self._records.values()]

    def import_state(self, records) -> None:
        self._records = {r["id"]: dict(r) for r in records}
