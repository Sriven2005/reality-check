from __future__ import annotations

import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from hindsight_integration import HindsightUnavailable
from reality_check.database import Database
from reality_check.memory import MemoryService
from reality_check.services import DecisionService, ValidationError


class FakeMemory:
    def __init__(self, *, recall_error=None, retain_error=None):
        self.recall_error = recall_error
        self.retain_error = retain_error
        self.retained = []
        self.queries = []

    def ensure_bank(self):
        return None

    def recall(self, query):
        self.queries.append(query)
        if self.recall_error:
            raise self.recall_error
        return ["Decision: Prior onboarding activation experiment. Prediction: 30% adoption. Actual outcome: 8% adoption. Actual metric: 8 adoption. Lesson: Make discovery visible."]

    def retain(self, **event):
        if self.retain_error:
            raise self.retain_error
        self.retained.append(event)


class DecisionServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1] / "data")
        self.db = Database(Path(self.temp.name) / "service.sqlite")

    def tearDown(self):
        self.temp.cleanup()

    def sample(self, **changes):
        return {
            "submission_key": "form-submission-1", "demo_key": None, "title": "Launch another onboarding feature",
            "description": "Launch a feature with a 25% adoption target.", "category": "Product",
            "decision_date": "2026-02-02", "reasoning": "A simpler flow should improve adoption.",
            "assumptions": ["Users will notice this feature during onboarding"],
            "expected_outcome": "25% adoption", "expected_metric": "adoption",
            "expected_value": 25.0, "expected_direction": "higher", **changes,
        }

    def test_record_recall_analysis_and_retain(self):
        memory = FakeMemory()
        result = DecisionService(self.db, memory).submit_decision(self.sample())
        self.assertTrue(result.created)
        self.assertEqual(result.recall_error, None)
        self.assertEqual(result.retain_error, None)
        self.assertIn("30%", result.evidence[0])
        self.assertIn("8%", result.analysis.challenge)
        self.assertEqual(len(memory.retained), 1)
        self.assertEqual(self.db.get_decision(result.decision["id"])["memory_sync_status"], "pending")

    def test_duplicate_submission_does_not_repeat_memory_calls(self):
        memory = FakeMemory()
        service = DecisionService(self.db, memory)
        first = service.submit_decision(self.sample())
        second = service.submit_decision(self.sample())
        self.assertTrue(first.created)
        self.assertFalse(second.created)
        self.assertEqual(len(memory.retained), 1)
        self.assertEqual(len(self.db.list_decisions()), 1)

    def test_hindsight_unavailable_is_reported_without_claiming_analysis(self):
        memory = FakeMemory(recall_error=HindsightUnavailable("local unavailable"))
        result = DecisionService(self.db, memory).submit_decision(self.sample())
        self.assertEqual(result.recall_error, "HindsightUnavailable")
        self.assertIsNone(result.analysis)
        self.assertEqual(len(memory.retained), 1)

    def test_retain_failure_leaves_exact_decision_saved(self):
        memory = FakeMemory(retain_error=HindsightUnavailable("offline"))
        result = DecisionService(self.db, memory).submit_decision(self.sample())
        self.assertEqual(result.retain_error, "HindsightUnavailable")
        self.assertIsNotNone(self.db.get_decision(result.decision["id"]))

    def test_required_assumption_validation(self):
        with self.assertRaises(ValidationError):
            DecisionService(self.db, FakeMemory()).submit_decision(self.sample(assumptions=[]))
        self.assertEqual(self.db.dashboard()["total"], 0)

    def test_numeric_values_must_be_finite(self):
        for value in (float("nan"), float("inf"), "not-a-number"):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                DecisionService(self.db, FakeMemory()).submit_decision(self.sample(submission_key=str(value), expected_value=value))

    def test_outcome_is_recorded_and_duplicate_not_retained_twice(self):
        memory = FakeMemory()
        service = DecisionService(self.db, memory)
        decision = service.submit_decision(self.sample()).decision
        outcome_data = {
            "decision_id": decision["id"], "actual_outcome": "8% adoption", "actual_metric": "adoption",
            "actual_value": 8.0, "root_cause": "The feature was not explained.", "lessons_learned": "Visibility matters.",
        }
        first, created, error = service.record_outcome(outcome_data)
        second, duplicate_created, _ = service.record_outcome(outcome_data)
        self.assertTrue(created)
        self.assertFalse(duplicate_created)
        self.assertIsNone(error)
        self.assertEqual(first["actual_value"], 8)
        self.assertEqual(len(memory.retained), 2)
        self.assertEqual(self.db.get_decision(decision["id"])["expected_value"], 25)

    def test_real_memory_service_keeps_failed_retain_as_retryable_event(self):
        decision, _ = self.db.create_decision(self.sample(id=str(uuid.uuid4())))

        class UnavailableAdapter:
            def __init__(self, *args, **kwargs):
                pass

            def verify_bank(self):
                return {"bank_id": "unit-test"}

            def close(self):
                pass

            def retain_event(self, *args, **kwargs):
                raise HindsightUnavailable("offline")

        service = MemoryService(self.db, "http://127.0.0.1:8888", "unit-test")
        with patch("reality_check.memory.HindsightDecisionMemory", UnavailableAdapter):
            with self.assertRaises(HindsightUnavailable):
                service.retain(
                    content="Decision event", document_id=f"rc-decision-{decision['id']}",
                    event_type="decision", decision_id=decision["id"],
                )
        pending = self.db.pending_memory_events()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["sync_status"], "failed")
        self.assertEqual(self.db.get_decision(decision["id"])["memory_sync_status"], "failed")


if __name__ == "__main__":
    unittest.main()
