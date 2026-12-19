"""Real end-to-end checks for SQLite + the running Hindsight API; no mocks."""

from __future__ import annotations

import json
from datetime import date
from urllib.request import urlopen

from reality_check.config import DATABASE_PATH, GROQ_API_KEY, GROQ_MODEL, HINDSIGHT_BANK_ID, HINDSIGHT_URL
from reality_check.database import Database
from reality_check.memory import MemoryService
from reality_check.services import DecisionService, seed_demo


def main() -> int:
    health_url = f"{HINDSIGHT_URL}/health"
    with urlopen(health_url, timeout=5) as response:
        health = json.loads(response.read().decode("utf-8"))
    if health.get("status") != "healthy" or health.get("database") != "connected":
        raise RuntimeError("Local Hindsight health check did not report a connected database")

    database = Database(DATABASE_PATH)
    memory = MemoryService(database, HINDSIGHT_URL, HINDSIGHT_BANK_ID)
    seed = seed_demo(database, memory)
    if seed["errors"] or seed["pending"]:
        raise RuntimeError(f"Demo seed has {seed['pending']} pending memory events")

    service = DecisionService(database, memory, GROQ_API_KEY, GROQ_MODEL)
    analysis, evidence, recall_error = service.analyze(
        title="Launch a second onboarding feature",
        proposal="Launch another onboarding feature and forecast 25% adoption.",
        assumptions=["Users will discover the feature in onboarding", "A simpler flow drives feature adoption"],
        metric="adoption", expected_value=25.0, direction="higher",
    )
    joined = "\n".join(evidence).lower()
    if recall_error or analysis is None or "8%" not in joined or "visibility" not in joined:
        raise AssertionError("Real Hindsight recall did not return the onboarding outcome and lesson")
    if not any("[Hindsight memory id:" in item for item in evidence):
        raise AssertionError("Recall evidence is missing Hindsight's memory identifier")
    challenge = analysis.challenge.casefold()
    if "30%" not in challenge or "8%" not in challenge or "visibility" not in challenge:
        raise AssertionError("The challenge was not dynamically grounded in recalled 30%/8% outcome evidence")

    key = "mvp-integration-verification-v1"
    decision_result = service.submit_decision({
        "submission_key": key, "demo_key": "mvp-integration-verification-v1",
        "title": "MVP integration verification decision (synthetic test)",
        "description": "Test a small guided setup prompt to reduce early activation friction.",
        "category": "Product", "decision_date": date.today().isoformat(),
        "reasoning": "A narrow test can validate the onboarding hypothesis.",
        "assumptions": ["New users will see and understand the prompt"],
        "expected_outcome": "At least 18% complete setup", "expected_metric": "setup completion",
        "expected_value": 18.0, "expected_direction": "higher",
    })
    if decision_result.retain_error:
        raise AssertionError("SQLite decision creation or real Hindsight retain failed")
    saved = Database(DATABASE_PATH).get_decision(decision_result.decision["id"])
    if not saved or saved["memory_sync_status"] != "synced":
        raise AssertionError("Decision did not persist and sync to Hindsight")

    outcome, created, outcome_error = service.record_outcome({
        "decision_id": saved["id"], "actual_outcome": "21% completed setup in the test cohort.",
        "actual_metric": "setup completion", "actual_value": 21.0,
        "root_cause": "The prompt appeared before the setup checklist.",
        "lessons_learned": f"MVP verification lesson {key}: measure prompt visibility by cohort.",
    })
    if outcome_error:
        raise AssertionError("Outcome save or real Hindsight retain failed")
    after_outcome = "\n".join(memory.recall(f"{key} measured setup completion result and lesson" )).lower()
    if "21%" not in after_outcome or "measure prompt visibility" not in after_outcome:
        raise AssertionError("Hindsight did not recall the newly retained outcome and lesson")

    report = {
        "status": "VERIFIED",
        "hindsight_health": health["status"],
        "bank_id": HINDSIGHT_BANK_ID,
        "ledger_decisions_including_test_record": database.dashboard()["total"],
        "demo_seed_events_pending": seed["pending"],
        "signature_recall": "8% onboarding outcome and visibility lesson returned by Hindsight",
        "signature_challenge": analysis.challenge,
        "decision_sqlite_persistence": "verified after opening a new Database instance",
        "decision_hindsight_retain": "verified",
        "outcome_hindsight_retain_and_recall": "verified",
        "analysis_mode": analysis.mode,
    }
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
