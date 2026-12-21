"""PrivacyPlatform facade and an API-like in-process router."""

from __future__ import annotations

from .audit import AuditLog
from .compliance import ComplianceEngine
from .config import PlatformConfig
from .consent import ConsentManager
from .cookies import CookieManager
from .dsr import DSRManager
from .errors import NotFoundError, PrivacyError, ValidationError
from .incidents import IncidentManager
from .inventory import InventoryManager
from .jurisdictions import list_jurisdictions
from .persistence import JsonStore
from .pia import PIAManager
from .policies import PolicyManager
from .reporting import ReportGenerator
from .retention import RetentionManager
from .vendors import VendorManager

STATE_VERSION = 1


class PrivacyPlatform:
    """One object wiring every subsystem together.

    Mutating facade methods write an audit entry, so the audit log is a
    faithful record of platform activity when callers use the facade.
    """

    def __init__(self, organization_name="Example Organization",
                 default_jurisdiction="GDPR", actor="privacy-team",
                 config: PlatformConfig | None = None):
        self.config = (config or PlatformConfig(
            organization_name=organization_name,
            default_jurisdiction=default_jurisdiction)).validate()
        self.actor = actor
        self.consents = ConsentManager()
        self.dsrs = DSRManager()
        self.inventory = InventoryManager()
        self.retention = RetentionManager()
        self.pias = PIAManager()
        self.incidents = IncidentManager(
            notification_hours=self.config.breach_notification_hours)
        self.vendors = VendorManager()
        self.cookies = CookieManager()
        self.policies = PolicyManager()
        self.audit = AuditLog()
        self.compliance = ComplianceEngine()
        self.reports = ReportGenerator()
        self.store = JsonStore()

    # -- audited facade operations -------------------------------------
    def _audit(self, action, entity_type, entity_id, details=""):
        self.audit.record(self.actor, action, entity_type, entity_id, details)

    def grant_consent(self, subject_id, purpose, lawful_basis="consent",
                      **kwargs) -> dict:
        record = self.consents.grant(
            subject_id, purpose, lawful_basis, **kwargs)
        self._audit("consent.granted", "consent", record["id"], purpose)
        return record

    def withdraw_consent(self, consent_id) -> dict:
        record = self.consents.withdraw(consent_id)
        self._audit("consent.withdrawn", "consent", consent_id)
        return record

    def is_consented(self, subject_id, purpose) -> bool:
        return self.consents.is_consented(subject_id, purpose)

    def create_dsr(self, subject_id, request_type, jurisdiction=None,
                   **kwargs) -> dict:
        record = self.dsrs.create(
            subject_id, request_type,
            jurisdiction or self.config.default_jurisdiction, **kwargs)
        self._audit("dsr.created", "dsr", record["id"], request_type)
        return record

    def add_asset(self, name, owner, system, **kwargs) -> dict:
        record = self.inventory.add_asset(name, owner, system, **kwargs)
        self._audit("asset.added", "asset", record["id"], name)
        return record

    def add_processing_activity(self, name, purpose, lawful_basis,
                                **kwargs) -> dict:
        record = self.inventory.add_processing_activity(
            name, purpose, lawful_basis, **kwargs)
        self._audit("activity.added", "activity", record["id"], name)
        return record

    def add_vendor(self, name, service, country, **kwargs) -> dict:
        record = self.vendors.add(name, service, country, **kwargs)
        self._audit("vendor.added", "vendor", record["id"], name)
        return record

    def report_incident(self, title, severity="medium", **kwargs) -> dict:
        record = self.incidents.report(title, severity, **kwargs)
        self._audit("incident.reported", "incident", record["id"], title)
        return record

    def create_pia(self, title, **kwargs) -> dict:
        record = self.pias.create(title, **kwargs)
        self._audit("pia.created", "pia", record["id"], title)
        return record

    def add_cookie(self, name, domain, category, **kwargs) -> dict:
        record = self.cookies.add(name, domain, category, **kwargs)
        self._audit("cookie.added", "cookie", record["id"], name)
        return record

    def create_policy(self, title, version, **kwargs) -> dict:
        record = self.policies.create(title, version, **kwargs)
        self._audit("policy.created", "policy", record["id"], title)
        return record

    def publish_policy(self, policy_id) -> dict:
        record = self.policies.publish(policy_id)
        self._audit("policy.published", "policy", policy_id)
        return record

    def add_retention_policy(self, category, retention_days, **kwargs) -> dict:
        record = self.retention.add_policy(
            category, retention_days, **kwargs)
        self._audit("retention.added", "retention", record["id"], category)
        return record

    # -- evaluation and reporting --------------------------------------
    def evaluate_compliance(self) -> dict:
        banner = self.cookies.banner_config()
        return self.compliance.evaluate(
            overdue_dsrs=len(self.dsrs.list_overdue()),
            open_dsrs=len([d for d in self.dsrs.list_all()
                           if d["status"] in ("received", "verifying",
                                              "in_progress", "extended")]),
            vendors_without_dpa=len(self.vendors.list_without_dpa()),
            total_vendors=len(self.vendors.list_all()),
            open_high_incidents=len([
                i for i in self.incidents.open_incidents()
                if i["severity"] in ("high", "critical")]),
            open_incidents=len(self.incidents.open_incidents()),
            published_policies=len(self.policies.list_all("published")),
            expired_consents=len(self.consents.list_all("expired")),
            granted_consents=len(self.consents.list_all("granted")),
            retention_policies=len(self.retention.list_policies()),
            assets=len(self.inventory.list_assets()),
            high_risk_pias=len(self.pias.list_high_risk()),
            cookies_without_banner=bool(
                banner["banner_required"] and banner["total_cookies"] == 0),
            audit_chain_valid=self.audit.verify_chain(),
        )

    def dashboard(self) -> dict:
        return self.reports.dashboard(self)

    def markdown_report(self) -> str:
        return self.reports.markdown_report(self)

    def json_report(self) -> str:
        return self.reports.json_report(self)

    # -- persistence ----------------------------------------------------
    def export_state(self) -> dict:
        return {
            "state_version": STATE_VERSION,
            "config": self.config.to_dict(),
            "consents": self.consents.export_state(),
            "dsrs": self.dsrs.export_state(),
            "inventory": self.inventory.export_state(),
            "retention": self.retention.export_state(),
            "pias": self.pias.export_state(),
            "incidents": self.incidents.export_state(),
            "vendors": self.vendors.export_state(),
            "cookies": self.cookies.export_state(),
            "policies": self.policies.export_state(),
            "audit": self.audit.export_state(),
        }

    def import_state(self, state: dict) -> "PrivacyPlatform":
        if not isinstance(state, dict):
            raise ValidationError("state must be a dictionary")
        if state.get("state_version") != STATE_VERSION:
            raise ValidationError(
                f"unsupported state_version: {state.get('state_version')!r}")
        self.config = PlatformConfig.from_dict(state.get("config", {}))
        self.consents.import_state(state.get("consents", []))
        self.dsrs.import_state(state.get("dsrs", []))
        self.inventory.import_state(state.get("inventory", {}))
        self.retention.import_state(state.get("retention", []))
        self.pias.import_state(state.get("pias", []))
        self.incidents.import_state(state.get("incidents", []))
        self.vendors.import_state(state.get("vendors", []))
        self.cookies.import_state(state.get("cookies", []))
        self.policies.import_state(state.get("policies", {}))
        self.audit.import_state(state.get("audit", []))
        return self

    def save(self, path) -> str:
        return self.store.save(path, self.export_state())

    @classmethod
    def load(cls, path) -> "PrivacyPlatform":
        platform = cls()
        return platform.import_state(platform.store.load(path))

    # -- API-like router -------------------------------------------------
    def handle_request(self, method: str, path: str,
                       payload: dict | None = None) -> tuple[int, dict]:
        """Dispatch a REST-like request without a web server.

        Returns ``(status_code, body_dict)``.
        """
        method = str(method).upper()
        route = "/" + str(path).strip().strip("/")
        payload = payload or {}
        try:
            if method == "GET" and route == "/health":
                return 200, {"status": "ok",
                             "organization": self.config.organization_name}
            if method == "GET" and route == "/dashboard":
                return 200, self.dashboard()
            if method == "GET" and route == "/jurisdictions":
                return 200, {"jurisdictions": list_jurisdictions()}
            if method == "GET" and route == "/vendors":
                return 200, {"vendors": self.vendors.list_all()}
            if method == "GET" and route == "/consents":
                return 200, {"consents": self.consents.list_all()}
            if method == "GET" and route == "/dsr":
                return 200, {"data_subject_requests": self.dsrs.list_all()}
            if method == "GET" and route == "/incidents":
                return 200, {"incidents": self.incidents.list_all()}
            if method == "GET" and route == "/report":
                return 200, {"markdown": self.markdown_report(),
                             "compliance": self.evaluate_compliance()}
            if method == "POST" and route == "/consents":
                record = self.grant_consent(
                    payload["subject_id"], payload["purpose"],
                    payload.get("lawful_basis", "consent"))
                return 201, record
            if method == "POST" and route == "/dsr":
                record = self.create_dsr(
                    payload["subject_id"], payload["request_type"],
                    payload.get("jurisdiction"))
                return 201, record
            if method == "POST" and route == "/vendors":
                record = self.add_vendor(
                    payload["name"], payload["service"], payload["country"],
                    dpa_signed=payload.get("dpa_signed", False))
                return 201, record
            if method == "POST" and route == "/incidents":
                record = self.report_incident(
                    payload["title"], payload.get("severity", "medium"),
                    affected_count=payload.get("affected_count", 0))
                return 201, record
            if method == "POST" and route == "/assets":
                record = self.add_asset(
                    payload["name"], payload["owner"], payload["system"])
                return 201, record
            return 404, {"error": f"no route for {method} {route}"}
        except KeyError as exc:
            return 400, {"error": f"missing field: {exc.args[0]}"}
        except NotFoundError as exc:
            return 404, {"error": str(exc)}
        except PrivacyError as exc:
            return 400, {"error": str(exc)}
