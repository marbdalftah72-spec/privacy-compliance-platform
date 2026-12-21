"""Data inventory and records of processing activities (RoPA)."""

from __future__ import annotations

from datetime import date

from .classification import SENSITIVITY_LEVELS
from .consent import LAWFUL_BASES
from .errors import DuplicateError, NotFoundError
from .models import DataAsset, ProcessingActivity
from .utils import generate_id
from .validation import (
    require_nonempty_str, validate_choice, validate_positive_int,
    validate_string_list,
)


class InventoryManager:
    def __init__(self):
        self._assets: dict[str, dict] = {}
        self._activities: dict[str, dict] = {}

    def add_asset(self, name, owner, system, categories=None,
                  location="", sensitivity="internal",
                  created_on=None) -> dict:
        clean_name = require_nonempty_str(name, "name")
        for asset in self._assets.values():
            if asset["name"].lower() == clean_name.lower():
                raise DuplicateError(f"asset already exists: {clean_name}")
        record = DataAsset(
            id=generate_id("asset"),
            name=clean_name,
            owner=require_nonempty_str(owner, "owner"),
            system=require_nonempty_str(system, "system"),
            categories=validate_string_list(categories, "categories"),
            location=location or "",
            sensitivity=validate_choice(
                sensitivity, SENSITIVITY_LEVELS, "sensitivity"),
            created_on=created_on or date.today().isoformat(),
        )
        self._assets[record.id] = record.to_dict()
        return dict(self._assets[record.id])

    def get_asset(self, asset_id: str) -> dict:
        if asset_id not in self._assets:
            raise NotFoundError(f"asset not found: {asset_id}")
        return dict(self._assets[asset_id])

    def list_assets(self, sensitivity: str | None = None) -> list[dict]:
        assets = list(self._assets.values())
        if sensitivity:
            validate_choice(sensitivity, SENSITIVITY_LEVELS, "sensitivity")
            assets = [a for a in assets if a["sensitivity"] == sensitivity]
        return [dict(a) for a in assets]

    def search_assets(self, query: str) -> list[dict]:
        needle = require_nonempty_str(query, "query").lower()
        results = []
        for asset in self._assets.values():
            haystack = " ".join([
                asset["name"], asset["owner"], asset["system"],
                asset["location"], " ".join(asset["categories"]),
            ]).lower()
            if needle in haystack:
                results.append(dict(asset))
        return results

    def add_processing_activity(self, name, purpose, lawful_basis,
                                categories=None, recipients=None,
                                retention_days=365) -> dict:
        record = ProcessingActivity(
            id=generate_id("activity"),
            name=require_nonempty_str(name, "name"),
            purpose=require_nonempty_str(purpose, "purpose"),
            lawful_basis=validate_choice(
                lawful_basis, LAWFUL_BASES, "lawful_basis"),
            categories=validate_string_list(categories, "categories"),
            recipients=validate_string_list(recipients, "recipients"),
            retention_days=validate_positive_int(
                retention_days, "retention_days"),
        )
        self._activities[record.id] = record.to_dict()
        return dict(self._activities[record.id])

    def list_activities(self) -> list[dict]:
        return [dict(a) for a in self._activities.values()]

    def ropa_export(self) -> dict:
        """Records-of-processing style export."""
        return {
            "generated_on": date.today().isoformat(),
            "asset_count": len(self._assets),
            "activity_count": len(self._activities),
            "assets": self.list_assets(),
            "processing_activities": self.list_activities(),
        }

    def export_state(self) -> dict:
        return {
            "assets": [dict(a) for a in self._assets.values()],
            "activities": [dict(a) for a in self._activities.values()],
        }

    def import_state(self, state: dict) -> None:
        self._assets = {a["id"]: dict(a) for a in state.get("assets", [])}
        self._activities = {
            a["id"]: dict(a) for a in state.get("activities", [])}
