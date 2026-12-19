# Hindsight Test Report — Phase 3.2

**Date:** 18 December 2026  
**Packages:** `hindsight-api==1.3.2`, `hindsight-client==1.3.2`, `pg0-embedded==0.18.1`  
**Service URL:** `http://127.0.0.1:8888`  
**Storage:** E: project-local pg0

## Result summary

The Hindsight service is running locally and passed real bank, retain, recall, second-decision, error-path, and restart-persistence checks. The API used `HINDSIGHT_API_LLM_PROVIDER=none` and local embeddings/reranking. These are genuine Hindsight API operations; they do not verify LLM-based extraction/reflection or Groq quota.

| Check | Status | Evidence |
|---|---|---|
| API health | **VERIFIED** | `/health` returned `status=healthy`, `database=connected`. |
| Bank creation and access | **VERIFIED** | Created and read back `reality-check-phase32`. |
| Retain | **VERIFIED** | Client returned `RetainResponse` for the onboarding decision. |
| Recall | **VERIFIED** | Distinct query returned one result containing the prediction (30%), actual 8%, root cause, and lesson. |
| New 25% proposal comparison | **VERIFIED** | New query retrieved the previous 30%-predicted/8%-actual outcome and visibility lesson. |
| Empty-history recall | **VERIFIED** | A separate empty test bank returned zero results. |
| Empty memory input | **VERIFIED** | API rejected it with HTTP 422 (`ApiException`). |
| Invalid bank ID | **VERIFIED** | API rejected it with HTTP 404 (`NotFoundException`). |
| Unavailable server | **VERIFIED** | A request to a deliberately unused loopback port failed with `TimeoutError`; adapter wraps connection failures without exposing exception details. |
| Restart persistence | **VERIFIED** | After clean service stop/start, a recall returned the original decision and its lesson (one result). |
| Mocked unit tests | **VERIFIED** | `python -m unittest discover -s tests -v`: 6 tests passed. |
| Dependency consistency | **VERIFIED** | `python -m pip check`: no broken requirements. |
| Process tree / loopback listeners | **VERIFIED** | One Hindsight API process; one E:-located PostgreSQL parent with its 14 PostgreSQL worker processes; API and database listeners are local. No duplicate service tree was found. |
| Groq provider/model/quota | **BLOCKED** | No local Groq credential was available, so account model access/quota and Groq-backed retain were not tested. |
| LLM-based reflect/extraction | **NOT TESTED** | Provider was `none`; chunk-mode retain/recall was verified. |

## Retained test decision

The test bank contains this actual retained memory:

> Decision: Launch a new onboarding feature. Reasoning: The team believes a simpler onboarding flow will improve activation. Prediction: 30% of new users will adopt the feature. Actual outcome: Only 8% adopted it. Root cause: The team did not adequately explain the feature during onboarding. Lesson: Feature availability does not guarantee adoption. User education and onboarding visibility matter.

The test verifies returned content from Hindsight's recall response; it does not simply echo the submitted input as recall. The second-decision query predicted 25% adoption and retrieved the 8% historical result.

An unrelated query against a populated bank can still retrieve the single stored memory in `none` mode. Therefore, the no-history behavior is tested against a separate empty bank; no claim is made that irrelevant-query filtering is reliable in this configuration.

## Storage isolation and C: incident

Verified pg0 data directory:

`E:\My Projects\RealityCheck\data\hindsight-pg0\home\instances\hindsight\data`

Verified pg0 home and extracted binaries:

- `E:\My Projects\RealityCheck\data\hindsight-pg0\home`
- `E:\My Projects\RealityCheck\data\hindsight-pg0\installation`

During an earlier Phase 3.2 startup attempt, the service unexpectedly accessed the pre-existing `C:\Users\DELL\.pg0` instance before the E: isolation settings were established. A comparison against the pre-start snapshot found changes to that C: tree, including its pg0 instance metadata and PostgreSQL files. The user authorized a graceful stop of this task-started instance; it was stopped using the bundled PostgreSQL 18.7 `pg_ctl` after pg0's stop command could not resolve the incomplete instance metadata. **C: was modified by that initial attempt.** No files were deleted, moved, or rolled back there.

After this incident, an E: baseline of the C: tree was captured. Comparison after the isolated E: service start, memory tests, stop, and restart found **0 added, 0 removed, and 0 changed files** relative to that baseline. The existing C: tree was left in place and was not reused as the Hindsight database.

All local Hindsight log files were scanned for PostgreSQL connection URIs and Groq key patterns. Three database URI patterns in the earlier raw stdout log were redacted in place; no Groq key pattern was found. Current reportable logs contain no detected credential patterns.

## Earlier setup cleanup record

The Phase 3.1 recovery removed 564 pip cache files from the failed installation window (618,245,147 bytes, approximately 589 MiB). Four older pip cache files were left untouched. No broad Temp, user-profile, or system cleanup was performed.

## Failure diagnosis and correction

The initial C: pg0 instance had a PostgreSQL data directory but lacked pg0's `instance.json`; the pg0 CLI could not resolve it for `info`/`stop`. Hindsight 1.3.2's embedded wrapper starts pg0 without a per-instance `data_dir`, so `PG0_DATA_DIR` did not isolate it. The supported correction was to set `PG0_HOME` and `PG0_INSTALLATION_DIR` to the project E: paths before launching Hindsight. `pg0 info --name hindsight --output json` then reported the E: data directory, and the API health check confirmed a connected database.

One restart attempt under restricted network permissions failed to load the local reranker because Hugging Face socket access returned WinError 10013. A permitted local startup completed model initialization and passed health and persistence checks. The service is currently running on loopback.

## Reproducible test commands

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe .\test_hindsight.py
# Stop and restart the service, then:
.\.venv\Scripts\python.exe .\test_hindsight.py --persistence-check
.\.venv\Scripts\python.exe -m pip check
```

Detailed local logs are under `logs\`. They are excluded from Git and should not be shared without review/redaction.

## Current blockers

- Groq API key, account model access, and quota remain unverified. A user-provided local credential and sufficient supported quota are needed to test Groq-backed Hindsight operations.
- Hindsight reflect operations were not tested; Phase 3.2's verified workflow uses real retain/recall in chunk mode.
- A recall from an empty bank returned no results, but relevance quality for arbitrary queries against populated banks has not been validated.

## Final verification addendum — 18 December 2026

- **VERIFIED** Current `/health` returned `healthy`, `database=connected`.
- **VERIFIED** `run_mvp_integration.py` made real retain and recall calls against the existing `reality-check-demo` bank. The returned Hindsight evidence included the 30% onboarding prediction, 8% actual result, recorded onboarding visibility explanation, and lesson; a dynamic deterministic challenge used that evidence for a new 25% target.
- **VERIFIED** Integration result reported decision retain, outcome/lesson retain and recall, SQLite reopen persistence, deterministic analysis, and zero pending seed events. Repeated execution is idempotent for its synthetic integration decision/outcome.
- **NOT TESTED in final run** Hindsight clean stop/restart. The service was left running to preserve the active demo. The original Phase 3.2 restart persistence test remains recorded above.
- **NOT TESTED** Groq; no credential is present and no request was sent.
- **LIMITATION** This final operation verifies the current API and retrieval scenario but does not upgrade the previous relevance caveat: provider `none` may return broad results, and app-level lexical screening is not semantic relevance scoring.
