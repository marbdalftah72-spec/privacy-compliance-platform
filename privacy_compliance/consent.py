"""Consent management."""

from __future__ import annotations

from datetime import date, timedelta

from .errors import NotFoundError, StateTransitionError
from .models import ConsentRecord
from .utils import generate_id, parse_date, utc_now_iso
from .validation import require_nonempty_str, validate_choice

LAWFUL_BASES = (
    "consent", "contract", "legal_obligation", "vital_interests",
    "public_task", "legitimate_interests",
)
CONSENT_STATUSES = ("granted", "withdrawn", "expired")


class ConsentManager:
    def __init__(self):
        self._records: dict[str, dict] = {}

    def grant(self, subject_id, purpose, lawful_basis="consent",
              version="1.0", source="web", granted_at=None) -> dict:
        record = ConsentRecord(
            id=generate_id("consent"),
            subject_id=require_nonempty_str(subject_id, "subject_id"),
            purpose=require_nonempty_str(purpose, "purpose").lower(),
            lawful_basis=validate_choice(
                lawful_basis, LAWFUL_BASES, "lawful_basis"),
            version=require_nonempty_str(version, "version"),
            source=require_nonempty_str(source, "source"),
            granted_at=granted_at or utc_now_iso(),
        )
        self._records[record.id] = record.to_dict()
        return dict(self._records[record.id])

    def get(self, consent_id: str) -> dict:
        if consent_id not in self._records:
            raise NotFoundError(f"consent not found: {consent_id}")
        return dict(self._records[consent_id])

    def withdraw(self, consent_id: str) -> dict:
        record = self.get(consent_id)
        if record["status"] != "granted":
            raise StateTransitionError(
                f"cannot withdraw consent in status {record['status']}")
        record["status"] = "withdrawn"
        record["withdrawn_at"] = utc_now_iso()
        self._records[consent_id] = record
        return dict(record)

    def withdraw_for_subject(self, subject_id: str, purpose: str) -> int:
        count = 0
        for record in self._records.values():
            if (record["subject_id"] == subject_id
                    and record["purpose"] == purpose.lower()
                    and record["status"] == "granted"):
                record["status"] = "withdrawn"
                record["withdrawn_at"] = utc_now_iso()
                count += 1
        return count

    def is_consented(self, subject_id: str, purpose: str) -> bool:
        return any(
            r["subject_id"] == subject_id
            and r["purpose"] == purpose.lower()
            and r["status"] == "granted"
            for r in self._records.values())

    def list_for_subject(self, subject_id: str) -> list[dict]:
        return [dict(r) for r in self._records.values()
                if r["subject_id"] == subject_id]

    def list_all(self, status: str | None = None) -> list[dict]:
        records = list(self._records.values())
        if status:
            validate_choice(status, CONSENT_STATUSES, "status")
            records = [r for r in records if r["status"] == status]
        return [dict(r) for r in records]

    def expire_old(self, max_age_days: int, today: date | None = None) -> int:
        today = today or date.today()
        cutoff = today - timedelta(days=max_age_days)
        count = 0
        for record in self._records.values():
            if record["status"] != "granted":
                continue
            if parse_date(record["granted_at"]) < cutoff:
                record["status"] = "expired"
                count += 1
        return count

    def purpose_summary(self) -> dict:
        summary: dict[str, dict] = {}
        for record in self._records.values():
            bucket = summary.setdefault(
                record["purpose"],
                {"granted": 0, "withdrawn": 0, "expired": 0})
            bucket[record["status"]] += 1
        return summary

    def export_state(self) -> list[dict]:
        return [dict(r) for r in self._records.values()]

    def import_state(self, records) -> None:
        self._records = {r["id"]: dict(r) for r in records}
