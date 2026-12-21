"""Typed exceptions used across the platform."""


class PrivacyError(Exception):
    """Base class for all platform errors."""


class ValidationError(PrivacyError):
    """Raised when caller input fails validation."""


class NotFoundError(PrivacyError):
    """Raised when a requested record does not exist."""


class DuplicateError(PrivacyError):
    """Raised when creating a record that already exists."""


class StateTransitionError(PrivacyError):
    """Raised when a workflow transition is not allowed."""


class PermissionDeniedError(PrivacyError):
    """Raised when an actor may not perform an action."""
