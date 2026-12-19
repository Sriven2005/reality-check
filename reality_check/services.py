from __future__ import annotations

import uuid
import math
from dataclasses import dataclass
from datetime import date
from typing import Any

from .analysis import Analysis, analyze_proposal
from .database import Database
from .memory import MemoryService, decision_narrative, outcome_narrative


class ValidationError(ValueError):
    pass


def validate_decision(data: dict[str, Any]) -> None:
    required = ("title", "description", "category", "reasoning", "expected_outcome", "expected_metric")
    missing = [field for field in required if not str(data.get(field, "")).strip()]
    if missing:
        raise ValidationError("Complete all required decision fields.")
    if len(data["title"].strip()) > 200 or len(data["description"].strip()) > 3000 or len(data["reasoning"].strip()) > 3000:
        raise ValidationError("Title must be at most 200 characters; description and reasoning must be at most 3,000 characters each.")
    assumptions = [str(item).strip() for item in data.get("assumptions", []) if str(item).strip()]
    if not assumptions:
        raise ValidationError("Add at least one explicit assumption.")
    if len(assumptions) > 10 or any(len(item) > 500 for item in assumptions):
        raise ValidationError("Provide up to 10 assumptions, each no longer than 500 characters.")
    try:
        expected_value = float(data.get("expected_value"))
        if not math.isfinite(expected_value):
            raise ValueError
    except (TypeError, ValueError):
        raise ValidationError("Enter a numeric expected value.")
    if len(data["expected_metric"].strip()) > 120:
        raise ValidationError("Metric names must be at most 120 characters.")
    if data.get("expected_direction") not in {"higher", "lower"}:
        raise ValidationError("Choose whether a higher or lower result is favorable.")
    try:
        date.fromisoformat(str(data.get("decision_date", "")))
    except ValueError as exc:
        raise ValidationError("Enter a valid decision date.") from exc


def validate_outcome(data: dict[str, Any]) -> None:
    required = ("actual_outcome", "actual_metric", "root_cause", "lessons_learned")
    if any(not str(data.get(key, "")).strip() for key in required):
        raise ValidationError("Complete the actual outcome, metric, root cause, and lesson.")
    try:
        actual_value = float(data.get("actual_value"))
        if not math.isfinite(actual_value):
            raise ValueError
    except (TypeError, ValueError):
        raise ValidationError("Enter a numeric actual value.")
    if any(len(str(data[key])) > 2000 for key in ("actual_outcome", "root_cause", "lessons_learned")) or len(str(data["actual_metric"])) > 120:
        raise ValidationError("Outcome, root cause, and lesson must each be at most 2,000 characters; metric names at most 120.")


@dataclass
class DecisionSubmission:
    decision: dict[str, Any]
    created: bool
    evidence: list[str]
    analysis: Analysis | None
    recall_error: str | None
    retain_error: str | None


class DecisionService:
    def __init__(self, database: Database, memory: MemoryService, groq_key: str = "", groq_model: str = ""):
        self.database = database
        self.memory = memory
        self.groq_key = groq_key
        self.groq_model = groq_model

    def submit_decision(self, data: dict[str, Any]) -> DecisionSubmission:
        validate_decision(data)
        record = {
            **data,
            "id": data.get("id") or str(uuid.uuid4()),
            "submission_key": data["submission_key"],
            "demo_key": data.get("demo_key"),
            "assumptions": [str(item).strip() for item in data["assumptions"] if str(item).strip()],
        }
        decision, created = self.database.create_decision(record)
        if not created:
            return DecisionSubmission(decision, False, [], None, None, None)

        # Recall first so the new proposal cannot be returned as its own historical evidence.
        evidence: list[str] = []
        analysis: Analysis | None = None
        recall_error: str | None = None
        try:
            evidence = self.memory.recall(self._decision_query(decision))
            analysis = analyze_proposal(
                title=decision["title"], proposal=decision["description"],
                assumptions=decision["assumptions"], metric=decision["expected_metric"],
                expected_value=decision["expected_value"], direction=decision["expected_direction"],
                evidence=evidence, api_key=self.groq_key, model=self.groq_model,
            )
            self.database.save_analysis(
                decision_id=decision["id"], proposal_title=decision["title"],
                analysis_text=analysis.assessment, historical_evidence=evidence,
                risk_level=analysis.risk_level, analysis_mode=analysis.mode,
            )
        except Exception as exc:
            recall_error = type(exc).__name__

        retain_error: str | None = None
        try:
            self.memory.retain(
                content=decision_narrative(decision, demo=bool(decision.get("demo_key"))),
                document_id=f"rc-decision-{decision['id']}", event_type="decision",
                decision_id=decision["id"],
            )
        except Exception as exc:
            retain_error = type(exc).__name__
        return DecisionSubmission(decision, True, evidence, analysis, recall_error, retain_error)

    def record_outcome(self, data: dict[str, Any]) -> tuple[dict[str, Any], bool, str | None]:
        validate_outcome(data)
        decision = self.database.get_decision(data["decision_id"])
        if not decision:
            raise ValidationError("Select an existing decision before recording an outcome.")
        outcome_data = {**data, "id": data.get("id") or str(uuid.uuid4())}
        outcome, created = self.database.create_outcome(outcome_data)
        if not created:
            return outcome, False, None
        error = None
        try:
            self.memory.retain(
                content=outcome_narrative(decision, outcome, demo=bool(decision.get("demo_key"))),
                document_id=f"rc-outcome-{outcome['id']}", event_type="outcome-lesson",
                decision_id=decision["id"], outcome_id=outcome["id"],
            )
        except Exception as exc:
            error = type(exc).__name__
        return outcome, True, error

    def analyze(self, *, title: str, proposal: str, assumptions: list[str], metric: str,
                expected_value: float | None, direction: str = "higher") -> tuple[Analysis | None, list[str], str | None]:
        if not title.strip() or not proposal.strip() or not metric.strip():
            raise ValidationError("Provide a proposal title, description, and metric.")
        if expected_value is None:
            raise ValidationError("Provide the expected metric value.")
        if not any(item.strip() for item in assumptions):
            raise ValidationError("Add at least one assumption to challenge.")
        try:
            evidence = self.memory.recall(self._decision_query({
                "title": title, "description": proposal, "assumptions": assumptions,
                "expected_metric": metric, "expected_value": expected_value,
            }))
        except Exception as exc:
            return None, [], type(exc).__name__
        result = analyze_proposal(
            title=title, proposal=proposal, assumptions=assumptions,
            metric=metric, expected_value=expected_value, direction=direction,
            evidence=evidence, api_key=self.groq_key, model=self.groq_model,
        )
        self.database.save_analysis(
            decision_id=None, proposal_title=title, analysis_text=result.assessment,
            historical_evidence=result.facts, risk_level=result.risk_level, analysis_mode=result.mode,
        )
        return result, evidence, None

    @staticmethod
    def _decision_query(decision: dict[str, Any]) -> str:
        return " ".join([
            decision.get("title", ""), decision.get("description", ""),
            decision.get("expected_metric", ""), "expected", str(decision.get("expected_value", "")),
            "assumptions", " ".join(decision.get("assumptions", [])),
        ])


def seed_demo(database: Database, memory: MemoryService) -> dict[str, Any]:
    """Idempotently populate three clearly labelled synthetic decisions and real memory events."""
    examples = [
        {
            "demo_key": "demo-onboarding-failure-v1", "submission_key": "demo-onboarding-failure-v1",
            "title": "Onboarding feature launch missed adoption target", "description": "Launch a new onboarding feature to help new customers activate faster.",
            "category": "Growth", "decision_date": "2025-02-03",
            "reasoning": "The team believed a simpler onboarding flow would improve activation and feature adoption.",
            "assumptions": ["Users will discover the new feature in the onboarding flow", "A simpler flow will increase adoption"],
            "expected_outcome": "At least 30% of new users adopt the feature", "expected_metric": "adoption", "expected_value": 30.0,
            "expected_direction": "higher",
        },
        {
            "demo_key": "demo-support-guide-success-v1", "submission_key": "demo-support-guide-success-v1",
            "title": "Add a guided support checklist", "description": "Offer a short self-serve checklist before a customer opens a support ticket.",
            "category": "Customer Experience", "decision_date": "2025-03-12",
            "reasoning": "Support logs showed that customers often missed two setup steps.",
            "assumptions": ["A visible checklist will help customers complete setup without contacting support"],
            "expected_outcome": "Reduce setup-related tickets", "expected_metric": "ticket reduction", "expected_value": 15.0,
            "expected_direction": "higher",
        },
        {
            "demo_key": "demo-pricing-test-pending-v1", "submission_key": "demo-pricing-test-pending-v1",
            "title": "Test an annual plan prompt", "description": "Offer eligible monthly subscribers an annual plan option during renewal.",
            "category": "Monetization", "decision_date": "2025-04-08",
            "reasoning": "A small prompt test can validate interest before a broader pricing change.",
            "assumptions": ["Subscribers value a modest annual discount"],
            "expected_outcome": "At least 10% of eligible subscribers select annual billing", "expected_metric": "annual plan adoption", "expected_value": 10.0,
            "expected_direction": "higher",
        },
    ]
    created = 0
    synced = 0
    failures: list[str] = []
    for item in examples:
        decision, is_new = database.create_decision({**item, "id": str(uuid.uuid4())})
        created += int(is_new)
        if is_new:
            try:
                memory.retain(
                    content=decision_narrative(decision, demo=True),
                    document_id=f"rc-decision-{decision['id']}", event_type="decision", decision_id=decision["id"],
                )
                synced += 1
            except Exception as exc:
                failures.append(f"{decision['title']}: {type(exc).__name__}")
        demo_outcomes = {
            "demo-onboarding-failure-v1": {
                "actual_outcome": "Only 8% of new users adopted the feature.",
                "actual_metric": "adoption", "actual_value": 8.0,
                "root_cause": "The team did not adequately explain the feature during onboarding.",
                "lessons_learned": "Feature availability does not guarantee adoption. User education and onboarding visibility matter.",
            },
            "demo-support-guide-success-v1": {
                "actual_outcome": "Setup-related tickets fell by 22% over the measurement window.",
                "actual_metric": "setup ticket reduction", "actual_value": 22.0,
                "root_cause": "The checklist surfaced the two commonly missed setup steps before support contact.",
                "lessons_learned": "Use support evidence to make self-serve guidance visible at the moment customers need it.",
            },
        }
        demo_outcome = demo_outcomes.get(decision["demo_key"])
        if demo_outcome and not database.get_outcome_for_decision(decision["id"]):
            outcome, new_outcome = database.create_outcome({
                "id": str(uuid.uuid4()), "decision_id": decision["id"], **demo_outcome,
            })
            if new_outcome:
                try:
                    memory.retain(
                        content=outcome_narrative(decision, outcome, demo=True),
                        document_id=f"rc-outcome-{outcome['id']}", event_type="outcome-lesson",
                        decision_id=decision["id"], outcome_id=outcome["id"],
                    )
                    synced += 1
                except Exception as exc:
                    failures.append(f"Onboarding outcome: {type(exc).__name__}")
    return {"decisions_created": created, "memory_events_synced": synced, "pending": len(database.pending_memory_events()), "errors": failures}

