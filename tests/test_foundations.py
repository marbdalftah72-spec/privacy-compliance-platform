import unittest

from privacy_compliance.audit import AuditLog
from privacy_compliance.classification import (
    categories_in_record, classify_field, classify_record,
    is_sensitive_category, record_sensitivity,
)
from privacy_compliance.config import PlatformConfig
from privacy_compliance.errors import NotFoundError, ValidationError
from privacy_compliance.jurisdictions import (
    deadline_days_for_dsr, get_jurisdiction, list_jurisdictions,
    rights_for, supports_right,
)
from privacy_compliance.masking import (
    anonymize_record, generalize_age, hash_identifier, mask_email,
    mask_name, mask_phone, pseudonymize, redact_text,
)
from privacy_compliance.utils import (
    chunked, clamp, days_between, generate_id, parse_date, slugify,
)
from privacy_compliance.validation import (
    sanitize_text, validate_country_code, validate_email,
    validate_positive_int, validate_url,
)


class ClassificationTests(unittest.TestCase):
    def test_classify_known_fields(self):
        self.assertEqual(classify_field("email").category, "contact")
        self.assertEqual(classify_field("diagnosis").category, "health")
        self.assertEqual(classify_field("iban").category, "financial")
        self.assertEqual(classify_field("gps_latitude").category, "location")
        self.assertEqual(classify_field("favorite_color").category, "general")

    def test_record_sensitivity_is_max(self):
        record = {"email": "a@example.com", "diagnosis": "x"}
        self.assertEqual(record_sensitivity(record), "restricted")
        self.assertEqual(record_sensitivity({}), "public")

    def test_categories_and_sensitive_flag(self):
        record = {"email": "a@example.com", "salary": 1}
        self.assertEqual(categories_in_record(record),
                         ["contact", "financial"])
        self.assertTrue(is_sensitive_category("health"))
        self.assertFalse(is_sensitive_category("contact"))
        self.assertEqual(len(classify_record(record)), 2)


class MaskingTests(unittest.TestCase):
    def test_mask_email_phone_name(self):
        self.assertEqual(mask_email("person@example.com"),
                         "p***@example.com")
        self.assertEqual(mask_email("not-an-email"), "***")
        self.assertEqual(mask_phone("+20 100 123 4567"), "***4567")
        self.assertEqual(mask_name("Ada Lovelace"), "A*** L***")

    def test_hash_and_pseudonym_stable(self):
        self.assertEqual(hash_identifier("s1"), hash_identifier("s1"))
        self.assertNotEqual(hash_identifier("s1"), hash_identifier("s2"))
        self.assertTrue(pseudonymize("s1").startswith("psn-"))

    def test_redact_text(self):
        text = redact_text("Mail person@example.com or call +1 555 123 4567")
        self.assertNotIn("person@example.com", text)
        self.assertIn("[email]", text)

    def test_anonymize_record(self):
        record = {"email": "person@example.com", "age": 34, "city": "Cairo"}
        result = anonymize_record(record, ["email", "age"])
        self.assertEqual(result["email"], "p***@example.com")
        self.assertIsNone(result["age"])
        self.assertEqual(result["city"], "Cairo")
        self.assertEqual(record["age"], 34)  # original untouched

    def test_generalize_age(self):
        self.assertEqual(generalize_age(34), "30-39")
        with self.assertRaises(ValueError):
            generalize_age(-1)


class JurisdictionTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(get_jurisdiction("gdpr").code, "GDPR")
        self.assertEqual(get_jurisdiction("UK-GDPR").code, "UK_GDPR")
        self.assertEqual(deadline_days_for_dsr("CCPA"), 45)
        self.assertEqual(len(list_jurisdictions()), 6)

    def test_rights(self):
        self.assertIn("access", rights_for("GDPR"))
        self.assertTrue(supports_right("CPRA", "opt_out"))
        self.assertFalse(supports_right("PIPEDA", "opt_out"))
        with self.assertRaises(NotFoundError):
            get_jurisdiction("MOON")


class AuditTests(unittest.TestCase):
    def test_chain_verifies(self):
        log = AuditLog()
        log.record("alice", "consent.granted", "consent", "c1")
        log.record("bob", "dsr.created", "dsr", "d1")
        self.assertEqual(len(log), 2)
        self.assertTrue(log.verify_chain())

    def test_tamper_detected(self):
        log = AuditLog()
        log.record("alice", "consent.granted", "consent", "c1")
        log._entries[0]["actor"] = "mallory"
        self.assertFalse(log.verify_chain())

    def test_query_filters(self):
        log = AuditLog()
        log.record("alice", "a", "consent", "c1")
        log.record("bob", "a", "consent", "c2")
        self.assertEqual(len(log.query(actor="alice")), 1)
        self.assertEqual(len(log.query(entity_type="consent")), 2)


class ValidationAndUtilsTests(unittest.TestCase):
    def test_validation_helpers(self):
        self.assertEqual(validate_email("A@Example.com"), "a@example.com")
        with self.assertRaises(ValidationError):
            validate_email("nope")
        self.assertEqual(validate_country_code("de"), "DE")
        with self.assertRaises(ValidationError):
            validate_country_code("DEU")
        self.assertEqual(validate_positive_int(3, "n"), 3)
        with self.assertRaises(ValidationError):
            validate_positive_int(0, "n")
        self.assertEqual(validate_url("https://example.com/x"),
                         "https://example.com/x")
        with self.assertRaises(ValidationError):
            validate_url("example.com")
        self.assertEqual(sanitize_text("  a   b\n c "), "a b c")

    def test_utils(self):
        self.assertTrue(generate_id("consent").startswith("consent-"))
        self.assertEqual(slugify("Privacy Policy 2.0"), "privacy-policy-2-0")
        self.assertEqual(
            days_between(parse_date("2026-01-01"),
                         parse_date("2026-01-11")), 10)
        self.assertEqual(clamp(150), 100)
        self.assertEqual(clamp(-5), 0)
        self.assertEqual(chunked([1, 2, 3, 4, 5], 2),
                         [[1, 2], [3, 4], [5]])

    def test_config_roundtrip_and_validation(self):
        config = PlatformConfig.from_dict(
            {"organization_name": "Org", "default_jurisdiction": "ccpa"})
        self.assertEqual(config.default_jurisdiction, "CCPA")
        with self.assertRaises(ValidationError):
            PlatformConfig.from_dict({"unknown_key": 1})
        with self.assertRaises(NotFoundError):
            PlatformConfig(default_jurisdiction="MOON").validate()


if __name__ == "__main__":
    unittest.main()
