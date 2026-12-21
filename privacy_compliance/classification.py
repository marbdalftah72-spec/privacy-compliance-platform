"""Data classification: category detection and sensitivity scoring."""

from __future__ import annotations

from dataclasses import asdict, dataclass

CATEGORY_KEYWORDS = {
    "health": ("health", "medical", "diagnosis", "patient", "blood"),
    "financial": ("iban", "bank", "salary", "income", "card", "payment",
                  "tax_id", "account_number"),
    "credentials": ("password", "token", "api_key", "auth", "pin"),
    "identity": ("passport", "national_id", "ssn", "date_of_birth", "dob",
                 "first_name", "last_name", "full_name"),
    "contact": ("email", "phone", "address", "postal"),
    "location": ("latitude", "longitude", "gps", "location", "geolocation"),
    "behavioral": ("click", "browsing", "purchase_history", "preference"),
    "technical": ("ip_address", "device_id", "user_agent", "cookie_id"),
}

# Ordered from most to least sensitive for tie-breaking.
SENSITIVITY = {
    "health": ("restricted", 100),
    "credentials": ("restricted", 95),
    "financial": ("confidential", 85),
    "identity": ("confidential", 80),
    "location": ("confidential", 70),
    "contact": ("internal", 50),
    "behavioral": ("internal", 45),
    "technical": ("internal", 35),
    "general": ("public", 10),
}

SENSITIVITY_LEVELS = ("public", "internal", "confidential", "restricted")


@dataclass
class ClassificationResult:
    field: str
    category: str
    sensitivity: str
    score: int

    def to_dict(self) -> dict:
        return asdict(self)


def classify_field(field_name: str) -> ClassificationResult:
    name = str(field_name).strip().lower()
    best_category = "general"
    best_score = -1
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in name:
                score = SENSITIVITY[category][1]
                if score > best_score:
                    best_category, best_score = category, score
    sensitivity, score = SENSITIVITY[best_category]
    return ClassificationResult(name, best_category, sensitivity, score)


def classify_record(record: dict) -> list[dict]:
    return [classify_field(k).to_dict() for k in sorted(record)]


def record_sensitivity(record: dict) -> str:
    if not record:
        return "public"
    results = [classify_field(k) for k in record]
    return max(results, key=lambda r: r.score).sensitivity


def categories_in_record(record: dict) -> list[str]:
    return sorted({classify_field(k).category for k in record})


def is_sensitive_category(category: str) -> bool:
    return SENSITIVITY.get(category, ("public", 0))[1] >= 70
