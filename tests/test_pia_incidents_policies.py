import unittest
from datetime import date, datetime, timedelta, timezone

from privacy_compliance.errors import StateTransitionError
from privacy_compliance.incidents import IncidentManager
from privacy_compliance.pia import PIAManager, risk_band, risk_score
from privacy_compliance.policies import PolicyManager
from privacy_compliance.retention import RetentionManager


class PIATests(unittest.TestCase):
    def setUp(self):
        self.manager = PIAManager()

    def test_risk_score_and_band(self):
        self.assertEqual(risk_score(3, 4), 12)
        self.assertEqual(risk_band(12), "medium")
        self.assertEqual(risk_band(20), "high")
        self.assertEqual(risk_band(4), "low")
        with self.assertRaises(ValueError):
            risk_score(0, 3)
        with self.assertRaises(ValueError):
            risk_score(3, 6)

    def test_create_add_risk_overall(self):
        pia = self.manager.create("Analytics rollout")
        risk = self.manager.add_risk(
            pia["id"], "Re-identification", 4, 5,
            mitigation="Aggregation", residual_likelihood=2,
            residual_impact=3)
        self.assertEqual(risk["score"], 20)
        self.assertEqual(self.manager.overall_score(pia["id"]), 6)
        self.assertEqual(self.manager.overall_band(pia["id"]), "low")

    def test_approval_requires_risks_and_approver(self):
        pia = self.manager.create("Empty PIA")
        self.manager.transition(pia["id"], "in_review")
        with self.assertRaises(StateTransitionError):
            self.manager.transition(pia["id"], "approved",
                                    approved_by="DPO")
        pia2 = self.manager.create("Real PIA")
        self.manager.add_risk(pia2["id"], "Risk", 2, 2)
        self.manager.transition(pia2["id"], "in_review")
        approved = self.manager.transition(
            pia2["id"], "approved", approved_by="DPO")
        self.assertEqual(approved["status"], "approved")

    def test_cannot_add_risk_after_approval(self):
        pia = self.manager.create("PIA")
        self.manager.add_risk(pia["id"], "Risk", 2, 2)
        self.manager.transition(pia["id"], "in_review")
        self.manager.transition(pia["id"], "approved", approved_by="DPO")
        with self.assertRaises(StateTransitionError):
            self.manager.add_risk(pia["id"], "Late risk", 1, 1)

    def test_high_risk_listing(self):
        pia = self.manager.create("Risky")
        self.manager.add_risk(pia["id"], "Big risk", 5, 5)
        self.manager.create("Calm")
        self.assertEqual(len(self.manager.list_high_risk()), 1)


class IncidentTests(unittest.TestCase):
    def setUp(self):
        self.manager = IncidentManager(notification_hours=72)

    def test_report_sets_deadline(self):
        reported = datetime(2026, 1, 1, tzinfo=timezone.utc)
        incident = self.manager.report(
            "Misdirected email", "medium", affected_count=12,
            reported_at=reported)
        self.assertEqual(
            incident["notification_deadline"],
            (reported + timedelta(hours=72)).isoformat())

    def test_notification_due(self):
        reported = datetime(2026, 1, 1, tzinfo=timezone.utc)
        incident = self.manager.report(
            "Breach", "high", reported_at=reported)
        self.assertFalse(self.manager.is_notification_due(
            incident["id"], now=reported + timedelta(hours=71)))
        self.assertTrue(self.manager.is_notification_due(
            incident["id"], now=reported + timedelta(hours=73)))
        self.assertAlmostEqual(
            self.manager.hours_remaining(
                incident["id"], now=reported + timedelta(hours=70)),
            2.0)

    def test_workflow_and_lessons(self):
        incident = self.manager.report("Breach", "high", affected_count=5)
        self.manager.transition(incident["id"], "investigating")
        self.manager.transition(incident["id"], "contained")
        self.manager.transition(incident["id"], "notified")
        closed = self.manager.transition(
            incident["id"], "closed", lessons="Rotate credentials faster")
        self.assertEqual(closed["lessons"], "Rotate credentials faster")
        self.assertEqual(self.manager.open_incidents(), [])
        self.assertEqual(self.manager.total_affected(), 5)

    def test_illegal_transition(self):
        incident = self.manager.report("Breach", "low")
        with self.assertRaises(StateTransitionError):
            self.manager.transition(incident["id"], "closed")


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.manager = PolicyManager()

    def test_publish_and_current(self):
        policy = self.manager.create("Privacy Policy", "1.0")
        self.assertIsNone(self.manager.current())
        self.manager.publish(policy["id"])
        self.assertEqual(self.manager.current()["version"], "1.0")

    def test_publishing_archives_previous(self):
        first = self.manager.create("Privacy Policy", "1.0")
        self.manager.publish(first["id"])
        second = self.manager.create("Privacy Policy", "2.0")
        self.manager.publish(second["id"])
        self.assertEqual(self.manager.get(first["id"])["status"], "archived")
        self.assertEqual(self.manager.current()["version"], "2.0")

    def test_acknowledgement_rate(self):
        policy = self.manager.create("Privacy Policy", "1.0")
        with self.assertRaises(StateTransitionError):
            self.manager.acknowledge("s1", policy["id"])
        self.manager.publish(policy["id"])
        self.manager.acknowledge("s1", policy["id"])
        self.manager.acknowledge("s2", policy["id"])
        self.assertEqual(
            self.manager.acknowledgement_rate(policy["id"], 4), 0.5)
        self.assertEqual(
            self.manager.acknowledgement_rate(policy["id"], 0), 0.0)


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.manager = RetentionManager()
        self.manager.add_policy("contact", 365, action="delete")

    def test_policy_lookup(self):
        self.assertIsNotNone(self.manager.policy_for_category("CONTACT"))
        self.assertIsNone(self.manager.policy_for_category("health"))

    def test_deletion_due(self):
        self.assertTrue(self.manager.is_due_for_deletion(
            "contact", "2024-01-01", today=date(2026, 1, 1)))
        self.assertFalse(self.manager.is_due_for_deletion(
            "contact", "2026-01-01", today=date(2026, 6, 1)))
        self.assertFalse(self.manager.is_due_for_deletion(
            "unknown", "2020-01-01", today=date(2026, 1, 1)))

    def test_evaluate_records(self):
        records = [
            {"id": "1", "category": "contact", "created_on": "2024-01-01"},
            {"id": "2", "category": "contact", "created_on": "2026-01-01"},
            {"id": "3", "category": "other", "created_on": "2024-01-01"},
        ]
        evaluated = self.manager.evaluate_records(
            records, today=date(2026, 6, 1))
        self.assertEqual(
            [r["due_for_deletion"] for r in evaluated],
            [True, False, False])
        self.assertEqual(
            len(self.manager.due_for_deletion(
                records, today=date(2026, 6, 1))), 1)

    def test_next_review_date(self):
        self.assertEqual(
            self.manager.next_review_date("2026-01-01", 90), "2026-04-01")


if __name__ == "__main__":
    unittest.main()
