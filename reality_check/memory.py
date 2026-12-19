from __future__ import annotations

import uuid
from typing import Any

from hindsight_integration import HindsightDecisionMemory, HindsightOperationError

from .database import Database


MISSION = (
    "Remember an organization's business decisions, rationale, assumptions, forecasts, "
    "observed outcomes, root causes, and lessons so future proposals can be challenged with evidence."
)


def result_texts(response: Any) -> list[str]:
    results = []
    for item in (getattr(response, "results", []) or []):
        text = str(getattr(item, "text", "")).strip()
        if not text:
            continue
        source = []
        memory_id = getattr(item, "id", None)
        document_id = getattr(item, "document_id", None)
        occurred = getattr(item, "mentioned_at", None) or getattr(item, "occurred_start", None)
        if memory_id:
            source.append(f"memory id: {memory_id}")
        if document_id:
            source.append(f"document: {document_id}")
        if occurred:
            source.append(f"occurred: {occurred}")
        header = f"[Hindsight {'; '.join(source)}]\n" if source else "[Hindsight memory]\n"
        results.append(header + text)
    return results


class MemoryService:
    def __init__(self, database: Database, base_url: str, bank_id: str, timeout: float = 45.0,
                 recall_budget: str = "mid"):
        self.database = database
        self.base_url = base_url
        self.bank_id = bank_id
        self.timeout = timeout
        if recall_budget not in {"low", "mid", "high"}:
            raise ValueError("recall_budget must be one of: low, mid, high")
        self.recall_budget = recall_budget

    def _client(self) -> HindsightDecisionMemory:
        return HindsightDecisionMemory(self.base_url, self.bank_id, timeout=self.timeout)

    def ensure_bank(self) -> None:
        memory = self._client()
        try:
            try:
                memory.verify_bank()
                return
            except HindsightOperationError:
                pass
            try:
                memory.create_bank("Reality Check Decision Memory", MISSION)
            except HindsightOperationError:
                # A second request distinguishes a bank-creation race from an unavailable API.
                memory.verify_bank()
            else:
                memory.verify_bank()
        finally:
            memory.close()

    def recall(self, query: str) -> list[str]:
        self.ensure_bank()
        memory = self._client()
        try:
            return result_texts(memory.recall_decisions(query, budget=self.recall_budget))
        finally:
            memory.close()

    def retain(self, *, content: str, document_id: str, event_type: str,
               decision_id: str | None = None, outcome_id: str | None = None) -> None:
        event = {
            "id": str(uuid.uuid4()), "decision_id": decision_id, "outcome_id": outcome_id,
            "event_type": event_type, "document_id": document_id, "content": content,
        }
        self.database.add_memory_event(event)
        self._sync_one(event)

    def _sync_one(self, event: dict[str, Any]) -> None:
        memory = None
        try:
            self.ensure_bank()
            memory = self._client()
            memory.retain_event(
                event["content"], document_id=event["document_id"],
                metadata={"kind": event["event_type"], "project": "reality-check"},
            )
        except Exception as exc:
            self.database.set_memory_event_status(event["document_id"], "failed", type(exc).__name__)
            raise
        else:
            self.database.set_memory_event_status(event["document_id"], "synced")
        finally:
            if memory is not None:
                memory.close()

    def sync_pending(self) -> tuple[int, int]:
        pending = self.database.pending_memory_events()
        succeeded = 0
        failed = 0
        for event in pending:
            try:
                self._sync_one(event)
                succeeded += 1
            except Exception:
                failed += 1
        return succeeded, failed


def decision_narrative(decision: dict[str, Any], *, demo: bool = False) -> str:
    source = "Clearly labelled synthetic demo data" if demo else "User-recorded business data"
    assumptions = "; ".join(decision["assumptions"])
    return (
        f"Record type: Decision\nSource: {source}\nDecision: {decision['title']}\nDate: {decision['decision_date']}\n"
        f"Description: {decision['description']}\nCategory: {decision['category']}\n"
        f"Reasoning: {decision['reasoning']}\nAssumptions: {assumptions}\n"
        f"Expected outcome: {decision['expected_outcome']}\n"
        f"Prediction: {decision['expected_value']:g} {decision['expected_metric']} "
        f"(target direction: {decision['expected_direction']})."
    )


def outcome_narrative(decision: dict[str, Any], outcome: dict[str, Any], *, demo: bool = False) -> str:
    source = "Clearly labelled synthetic demo data" if demo else "User-recorded business data"
    return (
        f"Record type: Outcome\nSource: {source}\nDecision: {decision['title']}\n"
        f"Expected outcome: {decision['expected_outcome']}\n"
        f"Prediction: {decision['expected_value']:g} {decision['expected_metric']}\n"
        f"Actual outcome: {outcome['actual_outcome']}\n"
        f"Actual metric: {outcome['actual_value']:g} {outcome['actual_metric']}\n"
        f"Root cause: {outcome['root_cause']}\nLesson: {outcome['lessons_learned']}"
    )

