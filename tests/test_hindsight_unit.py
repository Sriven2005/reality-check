import unittest
from unittest.mock import Mock

from hindsight_integration import (
    HindsightDecisionMemory,
    HindsightOperationError,
    HindsightUnavailable,
)


class HindsightDecisionMemoryUnitTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.memory = HindsightDecisionMemory(
            "http://127.0.0.1:8888",
            "unit-test-bank",
            client=self.client,
        )

    def test_retain_uses_selected_bank_and_document_id(self):
        self.memory.retain_decision(
            "Decision: improve onboarding.",
            document_id="decision-1",
            metadata={"kind": "decision"},
        )
        self.client.retain.assert_called_once_with(
            bank_id="unit-test-bank",
            content="Decision: improve onboarding.",
            document_id="decision-1",
            metadata={"kind": "decision"},
        )

    def test_empty_decision_is_rejected_before_api_call(self):
        with self.assertRaises(ValueError):
            self.memory.retain_decision("  ", document_id="decision-1")
        self.client.retain.assert_not_called()

    def test_empty_recall_query_is_rejected_before_api_call(self):
        with self.assertRaises(ValueError):
            self.memory.recall_decisions("")
        self.client.recall.assert_not_called()

    def test_connection_failure_is_wrapped_without_exception_details(self):
        self.client.recall.side_effect = TimeoutError("secret-bearing detail")
        with self.assertRaises(HindsightUnavailable) as caught:
            self.memory.recall_decisions("onboarding adoption")
        self.assertNotIn("secret-bearing detail", str(caught.exception))

    def test_api_error_is_wrapped_without_exception_details(self):
        self.client.retain.side_effect = RuntimeError("credential=do-not-log")
        with self.assertRaises(HindsightOperationError) as caught:
            self.memory.retain_decision("Decision", document_id="decision-1")
        self.assertNotIn("do-not-log", str(caught.exception))

    def test_close_closes_client(self):
        self.memory.close()
        self.client.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
