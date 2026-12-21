import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from privacy_compliance import PrivacyPlatform
from privacy_compliance.cli import build_demo_platform, main
from privacy_compliance.compliance import ComplianceEngine
from privacy_compliance.errors import NotFoundError, ValidationError
from privacy_compliance.persistence import JsonStore


def seeded_platform() -> PrivacyPlatform:
    platform = PrivacyPlatform(organization_name="Example Organization")
    policy = platform.create_policy("Privacy Policy", "2.0")
    platform.publish_policy(policy["id"])
    platform.grant_consent("subject-1", "marketing")
    platform.add_asset("Customer database", "Data team", "postgres",
                       categories=["contact"],
                       sensitivity="confidential")
    platform.add_vendor("Analytics Co", "analytics", "DE", dpa_signed=True)
    platform.add_retention_policy("contact", 730)
    return platform


class PlatformTests(unittest.TestCase):
    def test_facade_audits_mutations(self):
        platform = seeded_platform()
        self.assertGreaterEqual(len(platform.audit), 5)
        self.assertTrue(platform.audit.verify_chain())
        actions = {e["action"] for e in platform.audit.entries()}
        self.assertIn("consent.granted", actions)
        self.assertIn("policy.published", actions)

    def test_dashboard_shape(self):
        platform = seeded_platform()
        dash = platform.dashboard()
        self.assertEqual(dash["organization"], "Example Organization")
        self.assertEqual(dash["consents"]["granted"], 1)
        self.assertEqual(dash["vendors"]["without_dpa"], 0)
        self.assertTrue(dash["audit_chain_valid"])

    def test_compliance_score_good_when_seeded(self):
        platform = seeded_platform()
        evaluation = platform.evaluate_compliance()
        self.assertGreaterEqual(evaluation["score"], 75)
        codes = {f["code"] for f in evaluation["findings"]}
        self.assertNotIn("VENDOR_NO_DPA", codes)
        self.assertNotIn("NO_PUBLISHED_POLICY", codes)

    def test_compliance_findings_for_empty_platform(self):
        platform = PrivacyPlatform()
        evaluation = platform.evaluate_compliance()
        codes = {f["code"] for f in evaluation["findings"]}
        self.assertIn("NO_PUBLISHED_POLICY", codes)
        self.assertIn("EMPTY_INVENTORY", codes)
        self.assertLess(evaluation["score"], 100)

    def test_compliance_engine_grades(self):
        engine = ComplianceEngine()
        self.assertEqual(engine.grade(95), "excellent")
        self.assertEqual(engine.grade(80), "good")
        self.assertEqual(engine.grade(60), "needs_work")
        self.assertEqual(engine.grade(10), "critical")
        perfect = engine.evaluate(
            published_policies=1, assets=1, retention_policies=1,
            total_vendors=1)
        self.assertEqual(perfect["score"], 100)
        self.assertEqual(perfect["findings"], [])

    def test_markdown_and_json_reports(self):
        platform = seeded_platform()
        markdown = platform.markdown_report()
        self.assertIn("# Privacy Compliance Report", markdown)
        self.assertIn("Compliance score", markdown)
        payload = json.loads(platform.json_report())
        self.assertIn("dashboard", payload)
        self.assertIn("ropa", payload)

    def test_export_import_state_roundtrip(self):
        platform = seeded_platform()
        platform.create_dsr("subject-1", "access")
        restored = PrivacyPlatform().import_state(platform.export_state())
        self.assertTrue(restored.is_consented("subject-1", "marketing"))
        self.assertEqual(len(restored.dsrs.list_all()), 1)
        self.assertTrue(restored.audit.verify_chain())

    def test_import_rejects_bad_version(self):
        with self.assertRaises(ValidationError):
            PrivacyPlatform().import_state({"state_version": 99})

    def test_save_and_load_file(self):
        platform = seeded_platform()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "nested", "state.json")
            platform.save(path)
            loaded = PrivacyPlatform.load(path)
            self.assertTrue(loaded.is_consented("subject-1", "marketing"))


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.platform = seeded_platform()

    def test_health_and_dashboard_routes(self):
        status, body = self.platform.handle_request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")
        status, body = self.platform.handle_request("GET", "/dashboard")
        self.assertEqual(status, 200)
        self.assertIn("compliance_score", body)

    def test_create_routes(self):
        status, body = self.platform.handle_request(
            "POST", "/consents",
            {"subject_id": "s9", "purpose": "analytics"})
        self.assertEqual(status, 201)
        self.assertEqual(body["purpose"], "analytics")
        status, body = self.platform.handle_request(
            "POST", "/dsr",
            {"subject_id": "s9", "request_type": "erasure"})
        self.assertEqual(status, 201)
        status, body = self.platform.handle_request(
            "POST", "/vendors",
            {"name": "New Co", "service": "hosting", "country": "FR"})
        self.assertEqual(status, 201)

    def test_router_errors(self):
        status, body = self.platform.handle_request("GET", "/nope")
        self.assertEqual(status, 404)
        self.assertIn("error", body)
        status, body = self.platform.handle_request(
            "POST", "/consents", {"subject_id": "s1"})
        self.assertEqual(status, 400)
        status, body = self.platform.handle_request(
            "POST", "/consents",
            {"subject_id": "s1", "purpose": "x",
             "lawful_basis": "invalid"})
        self.assertEqual(status, 400)

    def test_list_routes(self):
        for route in ("/vendors", "/consents", "/dsr", "/incidents",
                      "/jurisdictions", "/report"):
            status, _body = self.platform.handle_request("GET", route)
            self.assertEqual(status, 200, route)


class PersistenceTests(unittest.TestCase):
    def test_json_store_roundtrip_and_missing(self):
        store = JsonStore()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.json")
            store.save(path, {"a": [1, 2, 3]})
            self.assertTrue(store.exists(path))
            self.assertEqual(store.load(path), {"a": [1, 2, 3]})
            with self.assertRaises(NotFoundError):
                store.load(os.path.join(tmp, "missing.json"))

    def test_json_store_invalid_json(self):
        store = JsonStore()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bad.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            with self.assertRaises(ValidationError):
                store.load(path)


class CLITests(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_demo_command(self):
        code, out, _ = self.run_cli(["demo"])
        self.assertEqual(code, 0)
        dash = json.loads(out)
        self.assertGreater(dash["consents"]["granted"], 0)

    def test_demo_platform_builder(self):
        platform = build_demo_platform()
        self.assertTrue(platform.audit.verify_chain())
        self.assertGreaterEqual(platform.evaluate_compliance()["score"], 50)

    def test_stateful_cli_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = os.path.join(tmp, "state.json")
            code, out, _ = self.run_cli(
                ["--state", state, "init",
                 "--organization", "CLI Org"])
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["initialized"])
            code, out, _ = self.run_cli(
                ["--state", state, "grant-consent",
                 "--subject", "s1", "--purpose", "marketing"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["status"], "granted")
            code, out, _ = self.run_cli(
                ["--state", state, "create-dsr",
                 "--subject", "s1", "--type", "access"])
            self.assertEqual(code, 0)
            code, out, _ = self.run_cli(["--state", state, "dashboard"])
            self.assertEqual(code, 0)
            dash = json.loads(out)
            self.assertEqual(dash["organization"], "CLI Org")
            self.assertEqual(dash["consents"]["granted"], 1)
            self.assertEqual(
                dash["data_subject_requests"]["total"], 1)

    def test_cli_report_and_jurisdictions(self):
        code, out, _ = self.run_cli(["report"])
        self.assertEqual(code, 0)
        self.assertIn("Privacy Compliance Report", out)
        code, out, _ = self.run_cli(["jurisdictions"])
        self.assertEqual(code, 0)
        self.assertEqual(len(json.loads(out)["jurisdictions"]), 6)

    def test_cli_error_exit_code(self):
        code, _out, err = self.run_cli(
            ["grant-consent", "--subject", "s1", "--purpose", "x",
             "--lawful-basis", "invalid"])
        self.assertEqual(code, 1)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
