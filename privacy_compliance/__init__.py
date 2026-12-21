"""Privacy Compliance Platform.

A dependency-free privacy operations platform: consent, data subject
requests, inventory/RoPA, classification, retention, PIAs, incidents,
vendors, cookies, policies, audit, compliance scoring and reporting.
"""

from .api import PrivacyPlatform
from .config import PlatformConfig
from .errors import (
    DuplicateError, NotFoundError, PrivacyError, StateTransitionError,
    ValidationError,
)

__version__ = "1.0.0"

__all__ = [
    "PrivacyPlatform",
    "PlatformConfig",
    "PrivacyError",
    "ValidationError",
    "NotFoundError",
    "DuplicateError",
    "StateTransitionError",
    "__version__",
]
