"""Data retention policies and deletion evaluation."""

from __future__ import annotations

from datetime import date, timedelta

from .errors import NotFoundError
from .utils import generate_id, parse_date
from .validation import (
    require_nonempty_str, validate_choice, validate_positive_int,
)

RETENTION_ACTIONS = ("delete", "anonymize", "archive", "review")


class RetentionManager:
    def __init__(self):
        self._policies: dict[str, dict] = {}

    def add_policy(self, category, retention_days, action="delete",
                   description="") -> dict:
        record = {
            "id": generate_id("retention"),
            "category": require_nonempty_str(category, "category").lower(),
            "retention_days": validate_positive_int(
                retention_days, "retention_days"),
            "action": validate_choice(action, RETENTION_ACTIONS, "action"),
            "description": description or "",
        }
        self._policies[record["id"]] = record
        return dict(record)

    def get_policy(self, policy_id: str) -> dict:
        if policy_id not in self._policies:
            raise NotFoundError(f"retention policy not found: {policy_id}")
        return dict(self._policies[policy_id])

    def policy_for_category(self, category: str) -> dict | None:
        needle = category.strip().lower()
        for policy in self._policies.values():
            if policy["category"] == needle:
                return dict(policy)
        return None

    def list_policies(self) -> list[dict]:
        return [dict(p) for p in self._policies.values()]

    def deletion_due_on(self, category: str, created_on: str):
        policy = self.policy_for_category(category)
        if policy is None:
            return None
        return parse_date(created_on) + timedelta(
            days=policy["retention_days"])

    def is_due_for_deletion(self, category: str, created_on: str,
                            today: date | None = None) -> bool:
        due = self.deletion_due_on(category, created_on)
        if due is None:
            return False
        return due <= (today or date.today())

    def evaluate_records(self, records, today: date | None = None) -> list[dict]:
        """Annotate records (each with category + created_on)."""
        today = today or date.today()
        evaluated = []
        for record in records:
            category = record.get("category", "")
            created = record.get("created_on", "")
            policy = self.policy_for_category(category)
            due = self.deletion_due_on(category, created) if created else None
            evaluated.append({
                **record,
                "policy_found": policy is not None,
                "action": policy["action"] if policy else "review",
                "deletion_due_on": due.isoformat() if due else None,
                "due_for_deletion": bool(due and due <= today),
            })
        return evaluated

    def due_for_deletion(self, records, today=None) -> list[dict]:
        return [r for r in self.evaluate_records(records, today)
                if r["due_for_deletion"]]

    def next_review_date(self, last_review: str, review_days: int = 90) -> str:
        return (parse_date(last_review)
                + timedelta(days=review_days)).isoformat()

    def export_state(self) -> list[dict]:
        return [dict(p) for p in self._policies.values()]

    def import_state(self, records) -> None:
        self._policies = {r["id"]: dict(r) for r in records}
