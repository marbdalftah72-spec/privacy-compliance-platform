"""Privacy impact assessments (PIA / DPIA)."""

from __future__ import annotations

from .errors import NotFoundError, StateTransitionError
from .utils import generate_id, utc_now_iso
from .validation import require_nonempty_str, validate_choice

PIA_STATUSES = ("draft", "in_review", "approved", "rejected")


def risk_score(likelihood: int, impact: int) -> int:
    for value, field in ((likelihood, "likelihood"), (impact, "impact")):
        if not isinstance(value, int) or isinstance(value, bool) \
                or not 1 <= value <= 5:
            raise ValueError(f"{field} must be an integer from 1 to 5")
    return likelihood * impact


def risk_band(score: int) -> str:
    if score >= 15:
        return "high"
    if score >= 8:
        return "medium"
    return "low"


class PIAManager:
    def __init__(self):
        self._records: dict[str, dict] = {}

    def create(self, title, activity_id="", owner="",
               description="") -> dict:
        record = {
            "id": generate_id("pia"),
            "title": require_nonempty_str(title, "title"),
            "activity_id": activity_id or "",
            "owner": owner or "",
            "description": description or "",
            "status": "draft",
            "risks": [],
            "created_at": utc_now_iso(),
            "approved_by": "",
        }
        self._records[record["id"]] = record
        return self._copy(record)

    def _copy(self, record: dict) -> dict:
        copied = dict(record)
        copied["risks"] = [dict(r) for r in record["risks"]]
        return copied

    def get(self, pia_id: str) -> dict:
        if pia_id not in self._records:
            raise NotFoundError(f"PIA not found: {pia_id}")
        return self._copy(self._records[pia_id])

    def add_risk(self, pia_id, description, likelihood, impact,
                 mitigation="", residual_likelihood=None,
                 residual_impact=None) -> dict:
        record = self.get(pia_id)
        if record["status"] == "approved":
            raise StateTransitionError(
                "cannot add risks to an approved PIA")
        score = risk_score(likelihood, impact)
        residual = None
        if residual_likelihood is not None and residual_impact is not None:
            residual = risk_score(residual_likelihood, residual_impact)
        risk = {
            "id": generate_id("risk"),
            "description": require_nonempty_str(description, "description"),
            "likelihood": likelihood,
            "impact": impact,
            "score": score,
            "band": risk_band(score),
            "mitigation": mitigation or "",
            "residual_score": residual,
        }
        record["risks"].append(risk)
        self._records[pia_id] = record
        return dict(risk)

    def overall_score(self, pia_id: str) -> int:
        record = self.get(pia_id)
        if not record["risks"]:
            return 0
        return max(
            (r["residual_score"] if r["residual_score"] is not None
             else r["score"]) for r in record["risks"])

    def overall_band(self, pia_id: str) -> str:
        return risk_band(self.overall_score(pia_id))

    def transition(self, pia_id: str, new_status: str,
                   approved_by: str = "") -> dict:
        status = validate_choice(new_status, PIA_STATUSES, "status")
        record = self.get(pia_id)
        allowed = {
            "draft": {"in_review"},
            "in_review": {"approved", "rejected", "draft"},
            "approved": set(),
            "rejected": {"draft"},
        }
        if status not in allowed[record["status"]]:
            raise StateTransitionError(
                f"cannot move PIA from {record['status']} to {status}")
        if status == "approved" and not record["risks"]:
            raise StateTransitionError(
                "cannot approve a PIA with no assessed risks")
        record["status"] = status
        if status == "approved":
            record["approved_by"] = require_nonempty_str(
                approved_by, "approved_by")
        self._records[pia_id] = record
        return self._copy(record)

    def list_all(self, status: str | None = None) -> list[dict]:
        records = list(self._records.values())
        if status:
            validate_choice(status, PIA_STATUSES, "status")
            records = [r for r in records if r["status"] == status]
        return [self._copy(r) for r in records]

    def list_high_risk(self) -> list[dict]:
        return [r for r in self.list_all()
                if self.overall_band(r["id"]) == "high"]

    def export_state(self) -> list[dict]:
        return [self._copy(r) for r in self._records.values()]

    def import_state(self, records) -> None:
        self._records = {r["id"]: self._copy(r) for r in records}
