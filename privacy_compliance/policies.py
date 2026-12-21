"""Privacy policy documents and acknowledgements."""

from __future__ import annotations

from .errors import NotFoundError, StateTransitionError
from .jurisdictions import get_jurisdiction
from .models import PolicyDocument
from .utils import generate_id, utc_now_iso
from .validation import require_nonempty_str


class PolicyManager:
    def __init__(self):
        self._records: dict[str, dict] = {}
        self._acknowledgements: list[dict] = []

    def create(self, title, version, jurisdiction="GDPR",
               content="") -> dict:
        profile = get_jurisdiction(jurisdiction)
        record = PolicyDocument(
            id=generate_id("policy"),
            title=require_nonempty_str(title, "title"),
            version=require_nonempty_str(version, "version"),
            jurisdiction=profile.code,
            content=content or "",
        )
        self._records[record.id] = record.to_dict()
        return dict(self._records[record.id])

    def get(self, policy_id: str) -> dict:
        if policy_id not in self._records:
            raise NotFoundError(f"policy not found: {policy_id}")
        return dict(self._records[policy_id])

    def publish(self, policy_id: str) -> dict:
        record = self.get(policy_id)
        if record["status"] == "published":
            raise StateTransitionError("policy is already published")
        # Archive any other published policy with the same title.
        for other in self._records.values():
            if (other["id"] != policy_id
                    and other["title"] == record["title"]
                    and other["status"] == "published"):
                other["status"] = "archived"
        record["status"] = "published"
        record["published_at"] = utc_now_iso()
        self._records[policy_id] = record
        return dict(record)

    def current(self, title: str | None = None) -> dict | None:
        published = [p for p in self._records.values()
                     if p["status"] == "published"
                     and (title is None or p["title"] == title)]
        if not published:
            return None
        published.sort(key=lambda p: p["published_at"])
        return dict(published[-1])

    def list_all(self, status: str | None = None) -> list[dict]:
        records = list(self._records.values())
        if status:
            records = [r for r in records if r["status"] == status]
        return [dict(r) for r in records]

    def acknowledge(self, subject_id: str, policy_id: str) -> dict:
        policy = self.get(policy_id)
        if policy["status"] != "published":
            raise StateTransitionError(
                "only published policies can be acknowledged")
        entry = {
            "subject_id": require_nonempty_str(subject_id, "subject_id"),
            "policy_id": policy_id,
            "version": policy["version"],
            "acknowledged_at": utc_now_iso(),
        }
        if entry not in self._acknowledgements:
            self._acknowledgements.append(entry)
        return dict(entry)

    def acknowledgements_for(self, policy_id: str) -> list[dict]:
        return [dict(a) for a in self._acknowledgements
                if a["policy_id"] == policy_id]

    def acknowledgement_rate(self, policy_id: str, total_subjects: int) -> float:
        if total_subjects <= 0:
            return 0.0
        unique = {a["subject_id"]
                  for a in self.acknowledgements_for(policy_id)}
        return round(min(len(unique) / total_subjects, 1.0), 4)

    def export_state(self) -> dict:
        return {
            "policies": [dict(p) for p in self._records.values()],
            "acknowledgements": [dict(a) for a in self._acknowledgements],
        }

    def import_state(self, state: dict) -> None:
        self._records = {p["id"]: dict(p) for p in state.get("policies", [])}
        self._acknowledgements = [
            dict(a) for a in state.get("acknowledgements", [])]
