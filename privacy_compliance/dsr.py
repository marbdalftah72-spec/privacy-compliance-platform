"""Data subject request (DSR) workflow."""

from __future__ import annotations

from datetime import date, timedelta

from .errors import NotFoundError, StateTransitionError
from .jurisdictions import get_jurisdiction
from .models import DataSubjectRequest
from .utils import generate_id, parse_date
from .validation import require_nonempty_str, validate_choice

REQUEST_TYPES = (
    "access", "erasure", "rectification", "portability", "restriction",
    "objection", "opt_out", "limit_sensitive", "anonymization",
    "non_discrimination",
)
DSR_STATUSES = (
    "received", "verifying", "in_progress", "extended",
    "fulfilled", "rejected",
)
ALLOWED_TRANSITIONS = {
    "received": {"verifying", "rejected"},
    "verifying": {"in_progress", "rejected"},
    "in_progress": {"extended", "fulfilled", "rejected"},
    "extended": {"in_progress", "fulfilled", "rejected"},
    "fulfilled": set(),
    "rejected": set(),
}
OPEN_STATUSES = {"received", "verifying", "in_progress", "extended"}


class DSRManager:
    def __init__(self):
        self._records: dict[str, dict] = {}

    def create(self, subject_id, request_type, jurisdiction="GDPR",
               received_on=None, assignee="") -> dict:
        profile = get_jurisdiction(jurisdiction)
        rtype = validate_choice(request_type, REQUEST_TYPES, "request_type")
        received = received_on or date.today().isoformat()
        received_date = parse_date(received)
        due = received_date + timedelta(days=profile.dsr_deadline_days)
        record = DataSubjectRequest(
            id=generate_id("dsr"),
            subject_id=require_nonempty_str(subject_id, "subject_id"),
            request_type=rtype,
            jurisdiction=profile.code,
            received_on=received_date.isoformat(),
            due_on=due.isoformat(),
            assignee=assignee or "",
        )
        self._records[record.id] = record.to_dict()
        return dict(self._records[record.id])

    def get(self, dsr_id: str) -> dict:
        if dsr_id not in self._records:
            raise NotFoundError(f"data subject request not found: {dsr_id}")
        return dict(self._records[dsr_id])

    def transition(self, dsr_id: str, new_status: str) -> dict:
        status = validate_choice(new_status, DSR_STATUSES, "status")
        record = self.get(dsr_id)
        if status not in ALLOWED_TRANSITIONS[record["status"]]:
            raise StateTransitionError(
                f"cannot move DSR from {record['status']} to {status}")
        record["status"] = status
        self._records[dsr_id] = record
        return dict(record)

    def extend(self, dsr_id: str, extra_days: int = 30) -> dict:
        if extra_days <= 0:
            raise StateTransitionError("extension must add days")
        record = self.get(dsr_id)
        if record["extended"]:
            raise StateTransitionError("DSR was already extended once")
        if record["status"] not in OPEN_STATUSES:
            raise StateTransitionError("only open DSRs can be extended")
        record["due_on"] = (
            parse_date(record["due_on"]) + timedelta(days=extra_days)
        ).isoformat()
        record["extended"] = True
        if record["status"] == "in_progress":
            record["status"] = "extended"
        self._records[dsr_id] = record
        return dict(record)

    def assign(self, dsr_id: str, assignee: str) -> dict:
        record = self.get(dsr_id)
        record["assignee"] = require_nonempty_str(assignee, "assignee")
        self._records[dsr_id] = record
        return dict(record)

    def add_note(self, dsr_id: str, note: str) -> dict:
        record = self.get(dsr_id)
        record["notes"] = list(record["notes"]) + [
            require_nonempty_str(note, "note")]
        self._records[dsr_id] = record
        return dict(record)

    def is_overdue(self, dsr_id: str, today: date | None = None) -> bool:
        record = self.get(dsr_id)
        today = today or date.today()
        return (record["status"] in OPEN_STATUSES
                and parse_date(record["due_on"]) < today)

    def list_all(self, status: str | None = None) -> list[dict]:
        records = list(self._records.values())
        if status:
            validate_choice(status, DSR_STATUSES, "status")
            records = [r for r in records if r["status"] == status]
        return [dict(r) for r in records]

    def list_overdue(self, today: date | None = None) -> list[dict]:
        return [r for r in self.list_all()
                if self.is_overdue(r["id"], today)]

    def list_for_subject(self, subject_id: str) -> list[dict]:
        return [dict(r) for r in self._records.values()
                if r["subject_id"] == subject_id]

    def export_state(self) -> list[dict]:
        return [dict(r) for r in self._records.values()]

    def import_state(self, records) -> None:
        self._records = {r["id"]: dict(r) for r in records}
