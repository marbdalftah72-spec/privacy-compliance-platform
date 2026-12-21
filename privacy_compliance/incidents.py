"""Privacy incident and data breach management."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .errors import NotFoundError, StateTransitionError
from .models import Incident
from .utils import generate_id, utc_now
from .validation import (
    require_nonempty_str, validate_choice, validate_positive_int,
    validate_string_list,
)

SEVERITIES = ("low", "medium", "high", "critical")
INCIDENT_STATUSES = (
    "reported", "investigating", "contained", "notified", "closed")
ALLOWED_TRANSITIONS = {
    "reported": {"investigating", "contained"},
    "investigating": {"contained", "notified"},
    "contained": {"notified", "closed"},
    "notified": {"closed"},
    "closed": set(),
}


class IncidentManager:
    def __init__(self, notification_hours: int = 72):
        self.notification_hours = notification_hours
        self._records: dict[str, dict] = {}

    def report(self, title, severity="medium", affected_count=0,
               categories=None, reported_at=None) -> dict:
        reported = reported_at or utc_now()
        if isinstance(reported, str):
            reported = datetime.fromisoformat(
                reported.replace("Z", "+00:00"))
        if reported.tzinfo is None:
            reported = reported.replace(tzinfo=timezone.utc)
        deadline = reported + timedelta(hours=self.notification_hours)
        record = Incident(
            id=generate_id("incident"),
            title=require_nonempty_str(title, "title"),
            severity=validate_choice(severity, SEVERITIES, "severity"),
            affected_count=validate_positive_int(
                affected_count, "affected_count", allow_zero=True),
            categories=validate_string_list(categories, "categories"),
            reported_at=reported.isoformat(),
            notification_deadline=deadline.isoformat(),
        )
        self._records[record.id] = record.to_dict()
        return dict(self._records[record.id])

    def get(self, incident_id: str) -> dict:
        if incident_id not in self._records:
            raise NotFoundError(f"incident not found: {incident_id}")
        return dict(self._records[incident_id])

    def transition(self, incident_id: str, new_status: str,
                   lessons: str = "") -> dict:
        status = validate_choice(
            new_status, INCIDENT_STATUSES, "status")
        record = self.get(incident_id)
        if status not in ALLOWED_TRANSITIONS[record["status"]]:
            raise StateTransitionError(
                f"cannot move incident from {record['status']} to {status}")
        record["status"] = status
        if lessons:
            record["lessons"] = lessons
        self._records[incident_id] = record
        return dict(record)

    def is_notification_due(self, incident_id: str,
                            now: datetime | None = None) -> bool:
        record = self.get(incident_id)
        if record["status"] in ("notified", "closed"):
            return False
        now = now or utc_now()
        deadline = datetime.fromisoformat(record["notification_deadline"])
        return now >= deadline

    def hours_remaining(self, incident_id: str,
                        now: datetime | None = None) -> float:
        record = self.get(incident_id)
        now = now or utc_now()
        deadline = datetime.fromisoformat(record["notification_deadline"])
        return (deadline - now).total_seconds() / 3600.0

    def list_all(self, status: str | None = None,
                 severity: str | None = None) -> list[dict]:
        records = list(self._records.values())
        if status:
            validate_choice(status, INCIDENT_STATUSES, "status")
            records = [r for r in records if r["status"] == status]
        if severity:
            validate_choice(severity, SEVERITIES, "severity")
            records = [r for r in records if r["severity"] == severity]
        return [dict(r) for r in records]

    def open_incidents(self) -> list[dict]:
        return [r for r in self.list_all() if r["status"] != "closed"]

    def total_affected(self) -> int:
        return sum(r["affected_count"] for r in self._records.values())

    def export_state(self) -> list[dict]:
        return [dict(r) for r in self._records.values()]

    def import_state(self, records) -> None:
        self._records = {r["id"]: dict(r) for r in records}
