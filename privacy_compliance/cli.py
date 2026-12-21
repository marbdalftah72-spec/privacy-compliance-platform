"""Command line interface.

State is kept in a JSON file (``--state``). Without a state file each
command runs against a fresh in-memory platform, which is handy for the
``demo`` command.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from .api import PrivacyPlatform
from .errors import PrivacyError


def build_demo_platform() -> PrivacyPlatform:
    platform = PrivacyPlatform(organization_name="Example Organization")
    policy = platform.create_policy(
        "Privacy Policy", "2.0", jurisdiction="GDPR",
        content="We process personal data lawfully and transparently.")
    platform.publish_policy(policy["id"])
    platform.grant_consent("subject-1", "marketing", "consent")
    platform.grant_consent("subject-1", "analytics", "consent")
    platform.grant_consent("subject-2", "marketing", "consent")
    platform.create_dsr("subject-1", "access", jurisdiction="GDPR")
    platform.add_asset(
        "Customer database", "Data team", "postgres",
        categories=["contact", "identity"], sensitivity="confidential")
    platform.add_processing_activity(
        "Order fulfilment", "Deliver purchased goods", "contract",
        categories=["contact"], recipients=["Delivery partner"],
        retention_days=730)
    platform.add_vendor("Analytics Co", "analytics", "DE", dpa_signed=True)
    platform.add_vendor("Email Sender", "email delivery", "IE",
                        dpa_signed=True)
    platform.add_retention_policy("contact", 730, action="delete")
    platform.add_cookie("session", "example.com", "strictly_necessary")
    platform.add_cookie("_analytics", "example.com", "analytics")
    pia = platform.create_pia("Analytics rollout", owner="Privacy team")
    platform.pias.add_risk(
        pia["id"], "Re-identification from analytics events", 3, 4,
        mitigation="Aggregate events and drop identifiers",
        residual_likelihood=2, residual_impact=3)
    return platform


def _load_platform(state_path: str | None) -> PrivacyPlatform:
    if state_path and os.path.exists(state_path):
        return PrivacyPlatform.load(state_path)
    return PrivacyPlatform()


def _save_platform(platform: PrivacyPlatform, state_path: str | None):
    if state_path:
        platform.save(state_path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="privacy-compliance",
        description="Privacy Compliance Platform CLI")
    parser.add_argument("--state", default=None,
                        help="path to a JSON state file")
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", help="create a new state file")
    init.add_argument("--organization", default="Example Organization")
    init.add_argument("--jurisdiction", default="GDPR")

    sub.add_parser("demo", help="run a seeded demo and print the dashboard")
    sub.add_parser("dashboard", help="print the dashboard as JSON")
    sub.add_parser("report", help="print a Markdown compliance report")

    consent = sub.add_parser("grant-consent", help="grant consent")
    consent.add_argument("--subject", required=True)
    consent.add_argument("--purpose", required=True)
    consent.add_argument("--lawful-basis", default="consent")

    dsr = sub.add_parser("create-dsr", help="create a data subject request")
    dsr.add_argument("--subject", required=True)
    dsr.add_argument("--type", required=True, dest="request_type")
    dsr.add_argument("--jurisdiction", default=None)

    vendor = sub.add_parser("add-vendor", help="register a vendor")
    vendor.add_argument("--name", required=True)
    vendor.add_argument("--service", required=True)
    vendor.add_argument("--country", required=True)
    vendor.add_argument("--dpa", action="store_true",
                        help="a data processing agreement is signed")

    incident = sub.add_parser("report-incident", help="report an incident")
    incident.add_argument("--title", required=True)
    incident.add_argument("--severity", default="medium")
    incident.add_argument("--affected", type=int, default=0)

    asset = sub.add_parser("add-asset", help="register a data asset")
    asset.add_argument("--name", required=True)
    asset.add_argument("--owner", required=True)
    asset.add_argument("--system", required=True)

    cookie = sub.add_parser("add-cookie", help="register a cookie")
    cookie.add_argument("--name", required=True)
    cookie.add_argument("--domain", required=True)
    cookie.add_argument("--category", required=True)

    sub.add_parser("jurisdictions", help="list jurisdiction profiles")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            platform = build_demo_platform()
            print(json.dumps(platform.dashboard(), indent=2))
            return 0
        if args.command == "init":
            platform = PrivacyPlatform(
                organization_name=args.organization,
                default_jurisdiction=args.jurisdiction)
            if args.state:
                platform.save(args.state)
            print(json.dumps({
                "initialized": True,
                "organization": platform.config.organization_name,
                "state": args.state,
            }, indent=2))
            return 0
        platform = _load_platform(args.state)
        if args.command == "dashboard":
            print(json.dumps(platform.dashboard(), indent=2))
        elif args.command == "report":
            print(platform.markdown_report())
        elif args.command == "grant-consent":
            print(json.dumps(platform.grant_consent(
                args.subject, args.purpose, args.lawful_basis), indent=2))
        elif args.command == "create-dsr":
            print(json.dumps(platform.create_dsr(
                args.subject, args.request_type, args.jurisdiction),
                indent=2))
        elif args.command == "add-vendor":
            print(json.dumps(platform.add_vendor(
                args.name, args.service, args.country,
                dpa_signed=args.dpa), indent=2))
        elif args.command == "report-incident":
            print(json.dumps(platform.report_incident(
                args.title, args.severity, affected_count=args.affected),
                indent=2))
        elif args.command == "add-asset":
            print(json.dumps(platform.add_asset(
                args.name, args.owner, args.system), indent=2))
        elif args.command == "add-cookie":
            print(json.dumps(platform.add_cookie(
                args.name, args.domain, args.category), indent=2))
        elif args.command == "jurisdictions":
            status, body = platform.handle_request("GET", "/jurisdictions")
            print(json.dumps(body, indent=2))
        _save_platform(platform, args.state)
        return 0
    except PrivacyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
