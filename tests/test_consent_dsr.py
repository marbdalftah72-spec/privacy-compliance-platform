import unittest
from datetime import date

from privacy_compliance.consent import ConsentManager
from privacy_compliance.dsr import DSRManager
from privacy_compliance.errors import (
    NotFoundError, StateTransitionError, ValidationError,
)


class ConsentTests(unittest.TestCase):
    def setUp(self):
        self.manager = ConsentManager()

    def test_grant_and_check(self):
        record = self.manager.grant("s1", "marketing")
        self.assertEqual(record["status"], "granted")
        self.assertTrue(self.manager.is_consented("s1", "marketing"))

    def test_not_consented_for_other_purpose(self):
        self.manager.grant("s1", "marketing")
        self.assertFalse(self.manager.is_consented("s1", "analytics"))

    def test_withdraw(self):
        record = self.manager.grant("s1", "marketing")
        withdrawn = self.manager.withdraw(record["id"])
        self.assertEqual(withdrawn["status"], "withdrawn")
        self.assertFalse(self.manager.is_consented("s1", "marketing"))

    def test_double_withdraw_raises(self):
        record = self.manager.grant("s1", "marketing")
        self.manager.withdraw(record["id"])
        with self.assertRaises(StateTransitionError):
            self.manager.withdraw(record["id"])

    def test_invalid_lawful_basis(self):
        with self.assertRaises(ValidationError):
            self.manager.grant("s1", "marketing", lawful_basis="because")

    def test_empty_subject_rejected(self):
        with self.assertRaises(ValidationError):
            self.manager.grant("  ", "marketing")

    def test_get_missing_raises(self):
        with self.assertRaises(NotFoundError):
            self.manager.get("consent-nope")

    def test_withdraw_for_subject_counts(self):
        self.manager.grant("s1", "marketing")
        self.manager.grant("s1", "marketing")
        self.manager.grant("s2", "marketing")
        self.assertEqual(self.manager.withdraw_for_subject("s1", "marketing"), 2)
        self.assertTrue(self.manager.is_consented("s2", "marketing"))

    def test_expire_old(self):
        self.manager.grant("s1", "marketing",
                           granted_at="2020-01-01T00:00:00+00:00")
        self.manager.grant("s2", "marketing",
                           granted_at="2026-01-01T00:00:00+00:00")
        expired = self.manager.expire_old(365, today=date(2026, 6, 1))
        self.assertEqual(expired, 1)
        self.assertEqual(len(self.manager.list_all("expired")), 1)

    def test_purpose_summary(self):
        self.manager.grant("s1", "marketing")
        record = self.manager.grant("s2", "marketing")
        self.manager.withdraw(record["id"])
        summary = self.manager.purpose_summary()
        self.assertEqual(summary["marketing"]["granted"], 1)
        self.assertEqual(summary["marketing"]["withdrawn"], 1)

    def test_export_import_roundtrip(self):
        self.manager.grant("s1", "marketing")
        other = ConsentManager()
        other.import_state(self.manager.export_state())
        self.assertTrue(other.is_consented("s1", "marketing"))


class DSRTests(unittest.TestCase):
    def setUp(self):
        self.manager = DSRManager()

    def test_create_gdpr_deadline(self):
        record = self.manager.create(
            "s1", "access", "GDPR", received_on="2026-01-01")
        self.assertEqual(record["due_on"], "2026-01-31")
        self.assertEqual(record["status"], "received")

    def test_create_ccpa_deadline(self):
        record = self.manager.create(
            "s1", "opt_out", "CCPA", received_on="2026-01-01")
        self.assertEqual(record["due_on"], "2026-02-15")

    def test_invalid_type(self):
        with self.assertRaises(ValidationError):
            self.manager.create("s1", "delete_everything")

    def test_unknown_jurisdiction(self):
        with self.assertRaises(NotFoundError):
            self.manager.create("s1", "access", "ATLANTIS")

    def test_happy_path_workflow(self):
        record = self.manager.create("s1", "access")
        self.manager.transition(record["id"], "verifying")
        self.manager.transition(record["id"], "in_progress")
        done = self.manager.transition(record["id"], "fulfilled")
        self.assertEqual(done["status"], "fulfilled")

    def test_illegal_transition(self):
        record = self.manager.create("s1", "access")
        with self.assertRaises(StateTransitionError):
            self.manager.transition(record["id"], "fulfilled")

    def test_extend_once(self):
        record = self.manager.create(
            "s1", "access", "GDPR", received_on="2026-01-01")
        self.manager.transition(record["id"], "verifying")
        self.manager.transition(record["id"], "in_progress")
        extended = self.manager.extend(record["id"], 30)
        self.assertEqual(extended["due_on"], "2026-03-02")
        self.assertEqual(extended["status"], "extended")
        with self.assertRaises(StateTransitionError):
            self.manager.extend(record["id"], 30)

    def test_overdue_detection(self):
        record = self.manager.create(
            "s1", "access", "GDPR", received_on="2026-01-01")
        self.assertTrue(
            self.manager.is_overdue(record["id"], today=date(2026, 3, 1)))
        self.assertEqual(
            len(self.manager.list_overdue(today=date(2026, 3, 1))), 1)

    def test_fulfilled_not_overdue(self):
        record = self.manager.create(
            "s1", "access", "GDPR", received_on="2026-01-01")
        self.manager.transition(record["id"], "verifying")
        self.manager.transition(record["id"], "in_progress")
        self.manager.transition(record["id"], "fulfilled")
        self.assertFalse(
            self.manager.is_overdue(record["id"], today=date(2027, 1, 1)))

    def test_assign_and_note(self):
        record = self.manager.create("s1", "erasure")
        self.manager.assign(record["id"], "privacy-team")
        noted = self.manager.add_note(record["id"], "Identity verified")
        self.assertEqual(noted["assignee"], "privacy-team")
        self.assertEqual(noted["notes"], ["Identity verified"])

    def test_list_for_subject(self):
        self.manager.create("s1", "access")
        self.manager.create("s1", "erasure")
        self.manager.create("s2", "access")
        self.assertEqual(len(self.manager.list_for_subject("s1")), 2)


if __name__ == "__main__":
    unittest.main()
