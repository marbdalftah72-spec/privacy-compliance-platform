"""Rule-based compliance findings and scoring."""

from __future__ import annotations

from .utils import clamp


class ComplianceEngine:
    """Evaluate platform state and produce findings plus a 0-100 score.

    Each finding carries a severity and a point deduction. The score is
    100 minus total deductions, clamped to [0, 100].
    """

    DEDUCTIONS = {"critical": 20, "high": 10, "medium": 5, "low": 2}

    def evaluate(self, *, overdue_dsrs=0, open_dsrs=0,
                 vendors_without_dpa=0, total_vendors=0,
                 open_high_incidents=0, open_incidents=0,
                 published_policies=0, expired_consents=0,
                 granted_consents=0, retention_policies=0,
                 assets=0, high_risk_pias=0, cookies_without_banner=False,
                 audit_chain_valid=True) -> dict:
        findings = []

        def add(severity, code, message):
            findings.append({
                "severity": severity,
                "code": code,
                "message": message,
                "deduction": self.DEDUCTIONS[severity],
            })

        if overdue_dsrs:
            add("critical", "DSR_OVERDUE",
                f"{overdue_dsrs} data subject request(s) overdue")
        if open_dsrs:
            add("low", "DSR_OPEN",
                f"{open_dsrs} data subject request(s) still open")
        if vendors_without_dpa:
            add("high", "VENDOR_NO_DPA",
                f"{vendors_without_dpa} vendor(s) without a DPA")
        if total_vendors == 0:
            add("low", "NO_VENDORS", "no vendors registered")
        if open_high_incidents:
            add("critical", "INCIDENT_HIGH_OPEN",
                f"{open_high_incidents} high/critical incident(s) open")
        elif open_incidents:
            add("medium", "INCIDENT_OPEN",
                f"{open_incidents} incident(s) open")
        if published_policies == 0:
            add("high", "NO_PUBLISHED_POLICY",
                "no published privacy policy")
        if expired_consents and granted_consents == 0:
            add("medium", "CONSENT_ALL_EXPIRED",
                "all consents have expired")
        if assets and retention_policies == 0:
            add("medium", "NO_RETENTION_POLICY",
                "assets exist but no retention policies are defined")
        if assets == 0:
            add("medium", "EMPTY_INVENTORY",
                "data inventory is empty")
        if high_risk_pias:
            add("high", "PIA_HIGH_RISK",
                f"{high_risk_pias} high-risk PIA(s) need attention")
        if cookies_without_banner:
            add("medium", "COOKIE_BANNER",
                "consent-required cookies exist without a banner config")
        if not audit_chain_valid:
            add("critical", "AUDIT_CHAIN",
                "audit log hash chain verification failed")

        total_deduction = sum(f["deduction"] for f in findings)
        score = clamp(100 - total_deduction)
        return {
            "score": int(score) if float(score).is_integer() else score,
            "grade": self.grade(score),
            "findings": findings,
            "finding_count": len(findings),
        }

    @staticmethod
    def grade(score: float) -> str:
        if score >= 90:
            return "excellent"
        if score >= 75:
            return "good"
        if score >= 50:
            return "needs_work"
        return "critical"
