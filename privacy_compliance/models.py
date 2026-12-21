"""Shared dataclasses. Managers store these as plain dictionaries."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ConsentRecord:
    id: str
    subject_id: str
    purpose: str
    lawful_basis: str
    status: str = "granted"
    version: str = "1.0"
    granted_at: str = ""
    withdrawn_at: str = ""
    source: str = "web"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DataSubjectRequest:
    id: str
    subject_id: str
    request_type: str
    jurisdiction: str
    status: str = "received"
    received_on: str = ""
    due_on: str = ""
    assignee: str = ""
    notes: list = field(default_factory=list)
    extended: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DataAsset:
    id: str
    name: str
    owner: str
    system: str
    categories: list = field(default_factory=list)
    location: str = ""
    sensitivity: str = "internal"
    created_on: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ProcessingActivity:
    id: str
    name: str
    purpose: str
    lawful_basis: str
    categories: list = field(default_factory=list)
    recipients: list = field(default_factory=list)
    retention_days: int = 365

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Vendor:
    id: str
    name: str
    service: str
    country: str
    dpa_signed: bool = False
    risk_level: str = "medium"
    categories: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Incident:
    id: str
    title: str
    severity: str
    affected_count: int = 0
    categories: list = field(default_factory=list)
    status: str = "reported"
    reported_at: str = ""
    notification_deadline: str = ""
    lessons: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class CookieRecord:
    id: str
    name: str
    domain: str
    category: str
    duration_days: int = 365
    provider: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PolicyDocument:
    id: str
    title: str
    version: str
    jurisdiction: str
    content: str = ""
    status: str = "draft"
    published_at: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class AuditEntry:
    sequence: int
    actor: str
    action: str
    entity_type: str
    entity_id: str
    details: str = ""
    timestamp: str = ""
    previous_hash: str = ""
    entry_hash: str = ""

    def to_dict(self) -> dict:
        return asdict(self)
