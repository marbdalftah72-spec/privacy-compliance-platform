import unittest

from privacy_compliance.cookies import CookieManager
from privacy_compliance.errors import DuplicateError, ValidationError
from privacy_compliance.inventory import InventoryManager
from privacy_compliance.vendors import VendorManager


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.manager = InventoryManager()

    def test_add_and_list_asset(self):
        asset = self.manager.add_asset(
            "Customer database", "Data team", "postgres",
            categories=["contact"], sensitivity="confidential")
        self.assertEqual(asset["sensitivity"], "confidential")
        self.assertEqual(len(self.manager.list_assets()), 1)
        self.assertEqual(
            len(self.manager.list_assets("confidential")), 1)
        self.assertEqual(len(self.manager.list_assets("public")), 0)

    def test_duplicate_asset_rejected(self):
        self.manager.add_asset("DB", "Owner", "postgres")
        with self.assertRaises(DuplicateError):
            self.manager.add_asset("db", "Owner", "mysql")

    def test_invalid_sensitivity(self):
        with self.assertRaises(ValidationError):
            self.manager.add_asset("DB", "Owner", "postgres",
                                   sensitivity="top-banana")

    def test_search_assets(self):
        self.manager.add_asset("Customer database", "Data team", "postgres",
                               categories=["contact"])
        self.manager.add_asset("Analytics warehouse", "BI", "snowflake")
        self.assertEqual(len(self.manager.search_assets("postgres")), 1)
        self.assertEqual(len(self.manager.search_assets("contact")), 1)
        self.assertEqual(len(self.manager.search_assets("missing")), 0)

    def test_processing_activity_and_ropa(self):
        self.manager.add_asset("DB", "Owner", "postgres")
        activity = self.manager.add_processing_activity(
            "Order fulfilment", "Deliver goods", "contract",
            categories=["contact"], retention_days=730)
        self.assertEqual(activity["retention_days"], 730)
        ropa = self.manager.ropa_export()
        self.assertEqual(ropa["asset_count"], 1)
        self.assertEqual(ropa["activity_count"], 1)

    def test_activity_invalid_basis(self):
        with self.assertRaises(ValidationError):
            self.manager.add_processing_activity(
                "X", "Y", "vibes")


class VendorTests(unittest.TestCase):
    def setUp(self):
        self.manager = VendorManager()

    def test_add_vendor_normalizes_country(self):
        vendor = self.manager.add("Analytics Co", "analytics", "de",
                                  dpa_signed=True)
        self.assertEqual(vendor["country"], "DE")

    def test_invalid_country(self):
        with self.assertRaises(ValidationError):
            self.manager.add("Co", "svc", "Germany")

    def test_duplicate_vendor(self):
        self.manager.add("Co", "svc", "DE")
        with self.assertRaises(DuplicateError):
            self.manager.add("co", "other", "FR")

    def test_without_dpa_and_signing(self):
        vendor = self.manager.add("Co", "svc", "DE")
        self.assertEqual(len(self.manager.list_without_dpa()), 1)
        self.manager.set_dpa_signed(vendor["id"], True)
        self.assertEqual(len(self.manager.list_without_dpa()), 0)

    def test_risk_assessment_low(self):
        vendor = self.manager.add("Co", "svc", "DE", dpa_signed=True,
                                  risk_level="low")
        result = self.manager.assess_risk(vendor["id"])
        self.assertEqual(result["band"], "low")
        self.assertEqual(result["findings"], [])

    def test_risk_assessment_high(self):
        vendor = self.manager.add("Co", "svc", "CN", dpa_signed=False,
                                  risk_level="high",
                                  categories=["health"])
        result = self.manager.assess_risk(vendor["id"])
        self.assertEqual(result["band"], "high")
        self.assertGreaterEqual(len(result["findings"]), 3)
        self.assertLessEqual(result["score"], 100)

    def test_find_by_name(self):
        self.manager.add("Analytics Co", "analytics", "DE")
        self.assertIsNotNone(self.manager.find_by_name("analytics co"))
        self.assertIsNone(self.manager.find_by_name("nope"))


class CookieTests(unittest.TestCase):
    def setUp(self):
        self.manager = CookieManager()

    def test_add_and_categories(self):
        self.manager.add("session", "example.com", "strictly_necessary")
        self.manager.add("_ga", "example.com", "analytics")
        self.assertEqual(
            self.manager.categories_in_use(),
            ["analytics", "strictly_necessary"])
        self.assertEqual(len(self.manager.list_by_category("analytics")), 1)

    def test_duplicate_cookie(self):
        self.manager.add("session", "example.com", "functional")
        with self.assertRaises(DuplicateError):
            self.manager.add("session", "EXAMPLE.com", "functional")

    def test_consent_required_logic(self):
        necessary = self.manager.add(
            "session", "example.com", "strictly_necessary")
        analytics = self.manager.add("_ga", "example.com", "analytics")
        self.assertFalse(self.manager.consent_required(necessary["id"]))
        self.assertTrue(self.manager.consent_required(analytics["id"]))

    def test_banner_config(self):
        self.manager.add("session", "example.com", "strictly_necessary")
        self.manager.add("_ga", "example.com", "analytics")
        config = self.manager.banner_config()
        self.assertTrue(config["banner_required"])
        self.assertEqual(config["total_cookies"], 2)
        necessary = [c for c in config["categories"]
                     if c["category"] == "strictly_necessary"][0]
        self.assertTrue(necessary["default_enabled"])

    def test_banner_not_required_for_necessary_only(self):
        self.manager.add("session", "example.com", "strictly_necessary")
        self.assertFalse(self.manager.banner_config()["banner_required"])

    def test_invalid_category(self):
        with self.assertRaises(ValidationError):
            self.manager.add("x", "example.com", "tracking-plus")


if __name__ == "__main__":
    unittest.main()
