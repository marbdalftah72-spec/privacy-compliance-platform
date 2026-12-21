"""Privacy jurisdiction profiles.

Deadlines and rights are simplified operational defaults for planning,
not legal advice.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .errors import NotFoundError


@dataclass(frozen=True)
class Jurisdiction:
    code: str
    name: str
    region: str
    dsr_deadline_days: int
    breach_notification_hours: int
    rights: tuple
    authority: str

    def to_dict(self) -> dict:
        data = asdict(self)
        data["rights"] = list(self.rights)
        return data


JURISDICTIONS = {
    "GDPR": Jurisdiction(
        "GDPR", "General Data Protection Regulation", "European Union",
        30, 72,
        ("access", "erasure", "rectification", "portability",
         "restriction", "objection"),
        "National supervisory authority"),
    "UK_GDPR": Jurisdiction(
        "UK_GDPR", "UK General Data Protection Regulation", "United Kingdom",
        30, 72,
        ("access", "erasure", "rectification", "portability",
         "restriction", "objection"),
        "Information Commissioner's Office"),
    "CCPA": Jurisdiction(
        "CCPA", "California Consumer Privacy Act", "California, US",
        45, 0,
        ("access", "erasure", "opt_out", "non_discrimination"),
        "California Attorney General"),
    "CPRA": Jurisdiction(
        "CPRA", "California Privacy Rights Act", "California, US",
        45, 0,
        ("access", "erasure", "rectification", "opt_out",
         "limit_sensitive", "portability"),
        "California Privacy Protection Agency"),
    "LGPD": Jurisdiction(
        "LGPD", "Lei Geral de Protecao de Dados", "Brazil",
        15, 0,
        ("access", "erasure", "rectification", "portability",
         "anonymization", "objection"),
        "Autoridade Nacional de Protecao de Dados"),
    "PIPEDA": Jurisdiction(
        "PIPEDA", "Personal Information Protection and Electronic "
        "Documents Act", "Canada",
        30, 0,
        ("access", "rectification", "objection"),
        "Office of the Privacy Commissioner of Canada"),
}


def normalize_code(code: str) -> str:
    return str(code).strip().upper().replace("-", "_").replace(" ", "_")


def get_jurisdiction(code: str) -> Jurisdiction:
    key = normalize_code(code)
    if key not in JURISDICTIONS:
        raise NotFoundError(f"unknown jurisdiction: {code!r}")
    return JURISDICTIONS[key]


def list_jurisdictions() -> list[dict]:
    return [JURISDICTIONS[k].to_dict() for k in sorted(JURISDICTIONS)]


def rights_for(code: str) -> list[str]:
    return list(get_jurisdiction(code).rights)


def deadline_days_for_dsr(code: str) -> int:
    return get_jurisdiction(code).dsr_deadline_days


def supports_right(code: str, right: str) -> bool:
    return right.strip().lower() in get_jurisdiction(code).rights
