from __future__ import annotations

import unittest
from types import SimpleNamespace

from reality_check.memory import result_texts


class MemoryEvidenceTests(unittest.TestCase):
    def test_recall_text_keeps_hindsight_source_identifiers(self):
        response = SimpleNamespace(results=[SimpleNamespace(
            text="Decision: A prior launch", id="memory-123", document_id="decision-456",
            mentioned_at="2026-02-01",
        )])
        result = result_texts(response)
        self.assertEqual(len(result), 1)
        self.assertIn("memory id: memory-123", result[0])
        self.assertIn("document: decision-456", result[0])
        self.assertIn("occurred: 2026-02-01", result[0])
        self.assertIn("Decision: A prior launch", result[0])


if __name__ == "__main__":
    unittest.main()
