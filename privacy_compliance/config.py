"""Platform configuration."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .errors import ValidationError
from .jurisdictions import get_jurisdiction
from .validation import require_nonempty_str, validate_positive_int


@dataclass
class PlatformConfig:
    organization_name: str = "Example Organization"
    default_jurisdiction: str = "GDPR"
    breach_notification_hours: int = 72
    retention_review_days: int = 90
    consent_expiry_days: int = 365
    data_protection_officer: str = ""

    def validate(self) -> "PlatformConfig":
        require_nonempty_str(self.organization_name, "organization_name")
        jurisdiction = get_jurisdiction(self.default_jurisdiction)
        self.default_jurisdiction = jurisdiction.code
        validate_positive_int(
            self.breach_notification_hours, "breach_notification_hours")
        validate_positive_int(
            self.retention_review_days, "retention_review_days")
        validate_positive_int(
            self.consent_expiry_days, "consent_expiry_days")
        return self

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PlatformConfig":
        if not isinstance(data, dict):
            raise ValidationError("config must be a dictionary")
        allowed = set(cls.__dataclass_fields__)
        unknown = set(data) - allowed
        if unknown:
            raise ValidationError(f"unknown config keys: {sorted(unknown)}")
        return cls(**data).validate()
