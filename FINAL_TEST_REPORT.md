# Final Test Report

**Execution date:** 18 December 2026  
**Project:** `E:\My Projects\RealityCheck`  
**Python:** project `.venv` (Python 3.12)

## Results

| Area | Status | Evidence |
|---|---|---|
| Unit suite | **VERIFIED** | `python -m unittest discover -s tests -v` — 27 tests passed in 19.4 seconds. Includes database, service validation, numeric finite-value validation, metric comparability/direction, analysis, mocked Hindsight failures, and Streamlit section navigation. |
| Dependency consistency | **VERIFIED** | `.venv\Scripts\python.exe -m pip check` — “No broken requirements found.” |
| Current Hindsight health | **VERIFIED** | `GET http://127.0.0.1:8888/health` returned `healthy`, `database=connected`. |
| Current Streamlit health | **VERIFIED** | `GET http://127.0.0.1:8501/_stcore/health` returned `ok`. |
| Real Hindsight bank and retain/recall | **VERIFIED** | `run_mvp_integration.py` executed against `reality-check-demo`. Returned the onboarding 8% outcome and visibility lesson; returned generated challenge cites the stored 30% forecast, 8% result, cause, lesson, and 25% new target. |
| SQLite reopen persistence | **VERIFIED** | Integration script opened a new `Database` instance and confirmed stored test decision. |
| Demo idempotency | **VERIFIED** | Integration result reported 4 ledger decisions including the single integration record, zero pending demo seed events. Stable IDs prevent repeated seed inserts. |
| Hindsight restart persistence in this final run | **NOT TESTED** | The live API was left running to avoid disrupting the shared demo. Earlier Phase 3.2 report documents a clean restart and recall against E: storage. |
| Real outage/invalid-bank integration in this final run | **NOT TESTED** | Unit tests mock adapter errors. Prior Phase 3.2 documented real empty-bank, invalid bank, invalid memory, unavailable-server, and restart checks. |
| Groq request/quota/model | **BLOCKED** | No local `.env`/Groq key is configured. No request was attempted. |
| Band Desktop workflow | **BLOCKED** | Application was not detected and not installed; no Band room workflow was run. |
| Browser screenshot/manual final pass | **NOT TESTED** | The current app was health checked and all Streamlit sections rendered through AppTest. The test harness is not a full browser visual audit; no screenshot artifact was generated. |

## Test commands

```powershell
Set-Location 'E:\My Projects\RealityCheck'
$env:TEMP = 'E:\pip-temp'
$env:TMP = 'E:\pip-temp'
$env:PIP_CACHE_DIR = 'E:\pip-cache'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe .\run_mvp_integration.py
.\.venv\Scripts\python.exe -m pip check
```

## Genuine signature evidence

The integration output reported status `VERIFIED`, Hindsight health `healthy`, bank `reality-check-demo`, “8% onboarding outcome and visibility lesson returned by Hindsight,” and deterministic challenge generated from the returned record. It explicitly notes SQLite persistence after reopening a new `Database` instance and successful decision/outcome retains. This is a genuine API test, not a mock or copied input presented as recall.

The app's retrieval safeguard is lexical topic overlap. Hindsight `none` provider can return broad raw matches; see `PHASE3_4_AUDIT_REPORT.md` for unrelated-query evaluation and known relevance limitations.
