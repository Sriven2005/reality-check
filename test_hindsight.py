"""Real Hindsight 1.3.2 integration checks; this file does not use mocks."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

from hindsight_client import Hindsight

from hindsight_integration import HindsightDecisionMemory


BANK_ID = "reality-check-phase32"
EMPTY_BANK_ID = "reality-check-empty-phase32"
DOCUMENT_ID = "rc-phase32-onboarding-30pct-to-8pct"
DECISION = (
    "Decision: Launch a new onboarding feature.\n"
    "Reasoning: The team believes a simpler onboarding flow will improve activation.\n"
    "Prediction: 30% of new users will adopt the feature.\n"
    "Actual outcome: Only 8% adopted it.\n"
    "Root cause: The team did not adequately explain the feature during onboarding.\n"
    "Lesson: Feature availability does not guarantee adoption. User education and "
    "onboarding visibility matter."
)


def _result_texts(response: Any) -> list[str]:
    return [str(getattr(item, "text", "")) for item in (getattr(response, "results", []) or [])]


def _status(exc: Exception) -> int | None:
    value = getattr(exc, "status", None)
    return value if isinstance(value, int) else None


def run_real_tests(base_url: str, timeout: float) -> dict[str, Any]:
    results: dict[str, Any] = {}
    memory = HindsightDecisionMemory(base_url, BANK_ID, timeout=timeout)
    try:
        created = memory.create_bank(
            name="Reality Check Phase 3.2 Verification",
            mission=(
                "Remember business decisions, assumptions, adoption predictions, "
                "observed outcomes, and practical lessons for future reviews."
            ),
        )
        config = memory.verify_bank()
        results["bank_creation"] = {
            "status": "VERIFIED",
            "created_bank_id": getattr(created, "bank_id", None),
            "verified_bank_id": config.get("bank_id") if isinstance(config, dict) else None,
        }

        retained = memory.retain_decision(
            DECISION,
            document_id=DOCUMENT_ID,
            metadata={"kind": "decision-outcome", "project": "reality-check"},
        )
        results["retain"] = {
            "status": "VERIFIED",
            "response_type": type(retained).__name__,
            "bank_id": getattr(retained, "bank_id", None),
        }

        recalled = memory.recall_decisions(
            "Which earlier onboarding feature missed its adoption target, what caused the shortfall, "
            "and what lesson should guide future launches?"
        )
        texts = _result_texts(recalled)
        combined = "\n".join(texts).lower()
        first_recall_ok = "8%" in combined and "onboarding" in combined and "visibility" in combined
        if not first_recall_ok:
            raise AssertionError("Hindsight recall did not return the prior outcome and lesson")
        results["recall"] = {
            "status": "VERIFIED",
            "result_count": len(texts),
            "returned_evidence": texts[:3],
        }

        second = memory.recall_decisions(
            "A team proposes another feature and predicts 25% adoption. Which previous onboarding "
            "outcome and lesson should challenge this forecast?"
        )
        second_texts = _result_texts(second)
        second_joined = "\n".join(second_texts).lower()
        second_ok = "8%" in second_joined and "30%" in second_joined and "visibility" in second_joined
        if not second_ok:
            raise AssertionError("Second-decision recall missed the historical adoption failure")
        results["second_decision"] = {
            "status": "VERIFIED",
            "new_prediction": "25% adoption",
            "recalled_historical_result": "8% adoption vs 30% predicted",
            "result_count": len(second_texts),
        }

        empty_client = Hindsight(base_url=base_url, timeout=timeout)
        try:
            empty_client.create_bank(
                bank_id=EMPTY_BANK_ID,
                name="Reality Check Empty Recall Test",
                mission="Empty bank used to confirm a no-history recall response.",
            )
            empty_response = empty_client.recall(
                bank_id=EMPTY_BANK_ID,
                query="Prior decisions about submarine coffee harvests",
                budget="low",
                include_chunks=True,
            )
            empty_texts = _result_texts(empty_response)
            results["no_relevant_memory"] = {
                "status": "VERIFIED" if not empty_texts else "FAILED",
                "result_count": len(empty_texts),
            }
            if empty_texts:
                raise AssertionError("Empty-bank recall unexpectedly returned memories")

            try:
                empty_client.retain(bank_id=BANK_ID, content="", document_id="rc-empty-invalid")
                results["empty_memory"] = {"status": "FAILED", "error": "empty retain accepted"}
            except Exception as exc:
                results["empty_memory"] = {
                    "status": "VERIFIED",
                    "error_type": type(exc).__name__,
                    "http_status": _status(exc),
                }

            try:
                empty_client.recall(bank_id="rc-bank-that-does-not-exist", query="test", budget="low")
                results["invalid_bank"] = {"status": "FAILED", "error": "invalid bank accepted"}
            except Exception as exc:
                results["invalid_bank"] = {
                    "status": "VERIFIED",
                    "error_type": type(exc).__name__,
                    "http_status": _status(exc),
                }
        finally:
            empty_client.close()
    finally:
        memory.close()

    offline = Hindsight(base_url="http://127.0.0.1:18888", timeout=2.0, max_attempts=1)
    try:
        try:
            offline.recall(bank_id=BANK_ID, query="server unavailable test")
            results["server_unavailable"] = {"status": "FAILED", "error": "unavailable server connected"}
        except Exception as exc:
            results["server_unavailable"] = {
                "status": "VERIFIED",
                "error_type": type(exc).__name__,
            }
    finally:
        offline.close()
    return results


def run_persistence_check(base_url: str, timeout: float) -> dict[str, Any]:
    memory = HindsightDecisionMemory(base_url, BANK_ID, timeout=timeout)
    try:
        response = memory.recall_decisions(
            "After service restart, retrieve the onboarding adoption decision, actual result, and lesson."
        )
        texts = _result_texts(response)
        combined = "\n".join(texts).lower()
        if "8%" not in combined or "visibility" not in combined:
            raise AssertionError("The decision was not recalled after restart")
        return {
            "status": "VERIFIED",
            "result_count": len(texts),
            "returned_evidence": texts[:3],
        }
    finally:
        memory.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=os.getenv("HINDSIGHT_URL", "http://127.0.0.1:8888"))
    parser.add_argument("--timeout", type=float, default=90.0)
    parser.add_argument("--persistence-check", action="store_true")
    args = parser.parse_args()
    try:
        result = (
            run_persistence_check(args.base_url, args.timeout)
            if args.persistence_check
            else run_real_tests(args.base_url, args.timeout)
        )
    except Exception as exc:
        print(json.dumps({"status": "FAILED", "error_type": type(exc).__name__}, ensure_ascii=True))
        return 1
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
