"""Dashboard statistics and report generation."""

from __future__ import annotations

import json
from datetime import date


class ReportGenerator:
    def dashboard(self, platform) -> dict:
        consents = platform.consents.list_all()
        dsrs = platform.dsrs.list_all()
        incidents = platform.incidents.list_all()
        evaluation = platform.evaluate_compliance()
        return {
            "organization": platform.config.organization_name,
            "generated_on": date.today().isoformat(),
            "compliance_score": evaluation["score"],
            "compliance_grade": evaluation["grade"],
            "consents": {
                "total": len(consents),
                "granted": sum(1 for c in consents
                               if c["status"] == "granted"),
                "withdrawn": sum(1 for c in consents
                                 if c["status"] == "withdrawn"),
                "expired": sum(1 for c in consents
                               if c["status"] == "expired"),
            },
            "data_subject_requests": {
                "total": len(dsrs),
                "open": sum(1 for d in dsrs if d["status"] in
                            ("received", "verifying", "in_progress",
                             "extended")),
                "overdue": len(platform.dsrs.list_overdue()),
                "fulfilled": sum(1 for d in dsrs
                                 if d["status"] == "fulfilled"),
            },
            "inventory": {
                "assets": len(platform.inventory.list_assets()),
                "processing_activities":
                    len(platform.inventory.list_activities()),
            },
            "vendors": {
                "total": len(platform.vendors.list_all()),
                "without_dpa": len(platform.vendors.list_without_dpa()),
            },
            "incidents": {
                "total": len(incidents),
                "open": len(platform.incidents.open_incidents()),
                "total_affected": platform.incidents.total_affected(),
            },
            "pias": {
                "total": len(platform.pias.list_all()),
                "high_risk": len(platform.pias.list_high_risk()),
            },
            "cookies": platform.cookies.banner_config(),
            "policies": {
                "total": len(platform.policies.list_all()),
                "published": len(platform.policies.list_all("published")),
            },
            "retention_policies": len(platform.retention.list_policies()),
            "audit_entries": len(platform.audit),
            "audit_chain_valid": platform.audit.verify_chain(),
        }

    def json_report(self, platform) -> str:
        payload = {
            "dashboard": self.dashboard(platform),
            "compliance": platform.evaluate_compliance(),
            "ropa": platform.inventory.ropa_export(),
        }
        return json.dumps(payload, indent=2, sort_keys=True)

    def markdown_report(self, platform) -> str:
        dash = self.dashboard(platform)
        evaluation = platform.evaluate_compliance()
        lines = [
            f"# Privacy Compliance Report — {dash['organization']}",
            "",
            f"Generated: {dash['generated_on']}",
            "",
            f"## Compliance score: {dash['compliance_score']}/100 "
            f"({dash['compliance_grade']})",
            "",
            "## Summary",
            "",
            f"- Consents granted: {dash['consents']['granted']} "
            f"(withdrawn {dash['consents']['withdrawn']}, "
            f"expired {dash['consents']['expired']})",
            f"- Data subject requests open: "
            f"{dash['data_subject_requests']['open']} "
            f"(overdue {dash['data_subject_requests']['overdue']})",
            f"- Data assets: {dash['inventory']['assets']}; processing "
            f"activities: {dash['inventory']['processing_activities']}",
            f"- Vendors: {dash['vendors']['total']} "
            f"(without DPA {dash['vendors']['without_dpa']})",
            f"- Incidents open: {dash['incidents']['open']} "
            f"(total affected {dash['incidents']['total_affected']})",
            f"- Published policies: {dash['policies']['published']}",
            f"- Audit entries: {dash['audit_entries']} "
            f"(chain valid: {dash['audit_chain_valid']})",
            "",
            "## Findings",
            "",
        ]
        if evaluation["findings"]:
            for finding in evaluation["findings"]:
                lines.append(
                    f"- [{finding['severity']}] {finding['code']}: "
                    f"{finding['message']}")
        else:
            lines.append("- No findings. All checks passed.")
        lines.append("")
        return "\n".join(lines)
