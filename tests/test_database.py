from __future__ import annotations

import tempfile
import unittest
import uuid
from pathlib import Path

from reality_check.database import Database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / "data")
        self.db = Database(Path(self.temp.name) / "test.sqlite")

    def tearDown(self):
        self.temp.cleanup()

    def sample(self, **overrides):
        return {
            "id": str(uuid.uuid4()), "submission_key": "submission-1", "demo_key": None,
            "title": "Improve onboarding", "description": "Add a guided setup flow.",
            "category": "Product", "decision_date": "2026-01-15", "reasoning": "Support data shows setup friction.",
            "assumptions": ["Users will see the guide"], "expected_outcome": "Increase activation",
            "expected_metric": "activation", "expected_value": 20.0, "expected_direction": "higher",
            **overrides,
        }

    def test_safe_initialization_and_schema_version(self):
        self.db.initialize()
        with self.db.connection() as conn:
            tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            foreign_keys = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        self.assertTrue({"decisions", "outcomes", "analyses", "memory_events"}.issubset(tables))
        self.assertEqual(version, 1)
        self.assertEqual(foreign_keys, 1)

    def test_decision_create_and_submission_deduplication(self):
        first, created = self.db.create_decision(self.sample())
        duplicate, duplicate_created = self.db.create_decision(self.sample(id=str(uuid.uuid4())))
        self.assertTrue(created)
        self.assertFalse(duplicate_created)
        self.assertEqual(first["id"], duplicate["id"])
        self.assertEqual(len(self.db.list_decisions()), 1)

    def test_outcome_keeps_original_prediction_and_updates_dashboard(self):
        decision, _ = self.db.create_decision(self.sample())
        outcome, created = self.db.create_outcome({
            "id": str(uuid.uuid4()), "decision_id": decision["id"],
            "actual_outcome": "Activation reached 8%.", "actual_metric": "activation",
            "actual_value": 8.0, "root_cause": "The guide was hard to find.",
            "lessons_learned": "Visibility matters.",
        })
        self.assertTrue(created)
        saved = self.db.get_decision(decision["id"])
        self.assertEqual(saved["expected_value"], 20.0)
        self.assertEqual(saved["status"], "outcome_recorded")
        self.assertEqual(outcome["actual_value"], 8.0)
        stats = self.db.dashboard()
        self.assertEqual(stats["failures"], 1)
        self.assertEqual(stats["successes"], 0)
        self.assertEqual(stats["recent_activity"][0]["event"], "Outcome recorded")
        self.assertEqual(stats["lessons"][0]["lessons_learned"], "Visibility matters.")

    def test_dashboard_only_classifies_matching_metrics_and_honors_direction(self):
        low_target, _ = self.db.create_decision(self.sample())
        self.db.create_outcome({"id": str(uuid.uuid4()), "decision_id": low_target["id"],
            "actual_outcome": "Below target", "actual_metric": "ACTIVATION", "actual_value": 18.0,
            "root_cause": "Cause", "lessons_learned": "Lesson"})
        lower_is_better, _ = self.db.create_decision(self.sample(id=str(uuid.uuid4()), submission_key="s2", expected_metric="cost", expected_value=10.0, expected_direction="lower"))
        self.db.create_outcome({"id": str(uuid.uuid4()), "decision_id": lower_is_better["id"],
            "actual_outcome": "Cost above target", "actual_metric": "cost", "actual_value": 12.0,
            "root_cause": "Cause", "lessons_learned": "Lesson"})
        incomparable, _ = self.db.create_decision(self.sample(id=str(uuid.uuid4()), submission_key="s3", expected_metric="tickets"))
        self.db.create_outcome({"id": str(uuid.uuid4()), "decision_id": incomparable["id"],
            "actual_outcome": "Fewer tickets", "actual_metric": "ticket reduction", "actual_value": 20.0,
            "root_cause": "Cause", "lessons_learned": "Lesson"})
        stats = self.db.dashboard()
        self.assertEqual(stats["failures"], 2)
        self.assertEqual(stats["successes"], 0)
        self.assertEqual(stats["not_comparable"], 1)

    def test_outcome_duplicate_is_ignored_and_orphan_is_rejected(self):
        decision, _ = self.db.create_decision(self.sample())
        data = {
            "id": str(uuid.uuid4()), "decision_id": decision["id"],
            "actual_outcome": "Result", "actual_metric": "activation", "actual_value": 12.0,
            "root_cause": "Cause", "lessons_learned": "Lesson",
        }
        self.assertTrue(self.db.create_outcome(data)[1])
        self.assertFalse(self.db.create_outcome({**data, "id": str(uuid.uuid4())})[1])
        with self.assertRaises(Exception):
            self.db.create_outcome({**data, "id": str(uuid.uuid4()), "decision_id": "missing"})

    def test_demo_reset_removes_only_demo_sqlite_records(self):
        demo, _ = self.db.create_decision(self.sample(demo_key="demo-v1", submission_key="demo-v1"))
        actual, _ = self.db.create_decision(self.sample(id=str(uuid.uuid4()), submission_key="actual-1"))
        self.assertEqual(self.db.reset_demo_records(), 1)
        self.assertIsNone(self.db.get_decision(demo["id"]))
        self.assertIsNotNone(self.db.get_decision(actual["id"]))
        self.assertEqual(self.db.reset_demo_records(), 0)


if __name__ == "__main__":
    unittest.main()
