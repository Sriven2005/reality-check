from __future__ import annotations

import unittest

from reality_check.analysis import analyze_proposal, deterministic_analysis


MEMORY = (
    "Decision: Launch a new onboarding feature.\n"
    "Reasoning: The team believed a simpler flow would improve activation.\n"
    "Assumptions: Users will notice the feature during onboarding.\n"
    "Prediction: 30% adoption (target direction: higher).\nActual outcome: Only 8% adoption.\n"
    "Root cause: The team did not adequately explain the feature during onboarding.\n"
    "Lesson: Feature availability does not guarantee adoption. User education and onboarding visibility matter."
)


class AnalysisTests(unittest.TestCase):
    def test_actual_recalled_evidence_creates_dynamic_challenge(self):
        result = deterministic_analysis(
            title="Launch another onboarding feature", proposal="Launch a feature with an adoption target.",
            assumptions=["Users will notice the feature during onboarding"], metric="adoption",
            expected_value=25, direction="higher", evidence=[MEMORY],
        )
        self.assertEqual(result.risk_level, "High")
        self.assertIn("30% adoption", result.challenge)
        self.assertIn("8% adoption", result.challenge)
        self.assertIn("not adequately explain", result.challenge)
        self.assertIn(MEMORY, result.facts)
        self.assertTrue(result.similarities)
        self.assertTrue(any("new favorable target" in item.lower() for item in result.contradictions))
        self.assertTrue(any("repeated assumption" in item.lower() for item in result.inferences))
        self.assertIn("Deterministic", result.mode)

    def test_repeated_assumption_uses_assumption_fields_and_meaningful_overlap(self):
        result = deterministic_analysis(
            title="New test", proposal="Test adoption", assumptions=["Users prefer mobile"],
            metric="adoption", expected_value=20, direction="higher", evidence=[MEMORY],
        )
        self.assertFalse(any("repeated assumption" in item.lower() for item in result.inferences))
        self.assertEqual(result.similarities, [])

    def test_unmatched_metric_is_not_compared_or_given_a_numeric_risk(self):
        result = deterministic_analysis(
            title="Improve customer satisfaction", proposal="Add a support feature",
            assumptions=["Customers will find help faster"], metric="customer satisfaction",
            expected_value=90, direction="higher", evidence=[
                "Decision: Support help workflow.\nPrediction: 70% resolution.\n"
                "Actual outcome: 60% resolution.\nActual metric: resolution.\n"
                "Root cause: The help workflow was hard to find.\nLesson: Improve support visibility."
            ],
        )
        self.assertEqual(result.risk_level, "Unrated")
        self.assertFalse(result.contradictions)
        self.assertIn("clearly names", result.challenge)

    def test_generic_test_word_does_not_make_history_relevant(self):
        result = deterministic_analysis(
            title="Mars oxygen telemetry pilot", proposal="Test oxygen telemetry in a Mars colony habitat.",
            assumptions=["Sensors will predict oxygen events"], metric="oxygen alerts",
            expected_value=25, direction="higher",
            evidence=["Decision: MVP integration verification decision. This synthetic test checks onboarding."],
        )
        self.assertEqual(result.facts, [])
        self.assertEqual(result.retrieved_count, 1)
        self.assertEqual(result.risk_level, "Unrated")
        self.assertIn("No historical comparison was made", result.challenge)

    def test_empty_evidence_does_not_invent_history(self):
        result = analyze_proposal(
            title="New pricing test", proposal="Test a new offer.", assumptions=["Customers will respond"],
            metric="conversion", expected_value=10, direction="higher", evidence=[], api_key="",
        )
        self.assertEqual(result.facts, [])
        self.assertIn("no historical", result.inferences[0].lower())
        self.assertIn("No retrieved historical decision", result.challenge)
        self.assertIn("Deterministic", result.mode)


if __name__ == "__main__":
    unittest.main()
