# Reality Check — Phase 3.1 / 3.2 Runtime Setup Report

**Updated:** 18 December 2026  
**Workspace:** `E:\My Projects\RealityCheck`

## Current status

The project environment is usable, the official Hindsight API/client are installed, and the embedded pg0 runtime has been configured on E:. The API is running on loopback and real bank/retain/recall, error handling, and restart-persistence checks passed. No application UI has been built in this runtime recovery task.

## Environment verification

| Item | Observed |
|---|---|
| Python | 3.12.0 |
| Virtual environment | `E:\My Projects\RealityCheck\.venv` |
| pip | 23.2.1 inside the venv |
| Git | 2.55.0.windows.3 |
| PowerShell | 7.6.9 |
| Hindsight API | `hindsight-api==1.3.2` |
| Hindsight client | `hindsight-client==1.3.2` |
| Embedded pg0 | `pg0-embedded==0.18.1` |
| Dependency consistency | `pip check` reports no broken requirements |
| Band Desktop | Earlier Phase 3.1 inventory did not detect it in PATH, processes, uninstall registry, or common install paths. A nonstandard/manual installation is not ruled out; not rechecked during Phase 3.2. |
| Git repository | This directory is not a Git repository, so ignore behavior cannot be verified with `git check-ignore`. `.gitignore` contains `.env`, `.venv`, local data, logs, caches, and runtime state exclusions. |

## C: cleanup and safety record

- Phase 3.1 removed only 564 pip cache files associated with the failed-install window: **618,245,147 bytes (~589 MiB)**. Four older pip cache files were left intact. No broad Temp or profile cleanup was performed.
- Before Phase 3.2 startup, the existing `C:\Users\DELL\.pg0` contained about 7,393 files / 360.1 MB. Its contents were considered pre-existing and uncertain.
- **Incident:** An initial Phase 3.2 Hindsight startup accessed the C: pg0 instance before the E: isolation variables were established. A pre-start snapshot comparison found changes to C: pg0, including addition of instance metadata and modifications to PostgreSQL files/WAL. The user authorized a graceful stop of this task-started instance. pg0's own stop command could not resolve the incomplete metadata; the bundled PostgreSQL 18.7 `pg_ctl` then stopped it cleanly. No C: files were deleted, moved, or rolled back. C: was modified by this attempt and is not claimed to be untouched.
- After stopping that instance, a snapshot baseline was captured. Comparison after the E: isolated start, test runs, clean stop and restart found **0 added, 0 removed, and 0 changed files** under the C: pg0 tree relative to that baseline.
- Existing C: pg0 was not reused as the Hindsight database. It remains on disk, stopped by the task's last known action; no C: cleanup is proposed here.

## E: runtime configuration

All new Hindsight data, extracted PostgreSQL binaries, model caches, logs, and temporary paths are on E:.

| Purpose | Verified location |
|---|---|
| pg0 home | `E:\My Projects\RealityCheck\data\hindsight-pg0\home` |
| PostgreSQL binaries | `E:\My Projects\RealityCheck\data\hindsight-pg0\installation\18.7.0` |
| Actual pg0 data directory | `E:\My Projects\RealityCheck\data\hindsight-pg0\home\instances\hindsight\data` |
| Hugging Face/Torch/XDG caches | Under `E:\My Projects\RealityCheck\data\` |
| Logs | `E:\My Projects\RealityCheck\logs` |
| Temporary files / pip cache | `E:\pip-temp`, `E:\pip-cache` |

Startup sets the verified pg0 options `PG0_HOME` and `PG0_INSTALLATION_DIR`, and Hindsight's `HINDSIGHT_API_DATABASE_URL=pg0`. `PG0_DATA_DIR` is not used. The API and database listen on local addresses only. The reproducible scripts are `start_hindsight.ps1` and `stop_hindsight.ps1`; see [HINDSIGHT_SETUP.md](HINDSIGHT_SETUP.md).

## Hindsight service and test status

| Check | Result |
|---|---|
| Local service | **VERIFIED** — `http://127.0.0.1:8888` |
| Health | **VERIFIED** — `status=healthy`, `database=connected` |
| Bank creation/access | **VERIFIED** — `reality-check-phase32` |
| Real retain | **VERIFIED** — onboarding decision retained via official 1.3.2 client |
| Semantic recall | **VERIFIED** — distinct query returned 30% predicted, 8% actual, root cause, lesson |
| Proposed 25% decision context | **VERIFIED** — previous 8% outcome and lesson retrieved |
| Empty bank recall | **VERIFIED** — zero results |
| Invalid input/bank | **VERIFIED** — HTTP 422 and 404 handled |
| Unavailable server | **VERIFIED** — timeout handled by adapter |
| Restart persistence | **VERIFIED** — recalled the same outcome and lesson after service restart |
| Unit tests | **VERIFIED** — 6 mocked adapter tests passed |
| Real integration checks | **VERIFIED** — `test_hindsight.py` passed the real API checks |
| `pip check` | **VERIFIED** — no broken requirements |
| Process tree / listeners | **VERIFIED** — one API process and one E:-located PostgreSQL parent with 14 worker processes; the two service listeners are local, with no duplicate service tree found |

The service currently uses `HINDSIGHT_API_LLM_PROVIDER=none`, local embeddings, and a local reranker. Real retain and recall work in this mode. LLM-backed reflection/extraction has not been tested.

## Groq configuration and provider status

- No `.env` or Groq credential was available; values were checked for presence only and never printed.
- **Groq account model access and quota: BLOCKED / NOT VERIFIED.** Hindsight's current model guidance warns that free Groq quota can be below the token usage of retain. No Groq-backed retain was attempted without a credential.
- The `.env.example` includes the documented variable names and example model placeholder. Do not mistake placeholders for working configuration. Supply a local key with sufficient quota, or select another supported provider, before enabling LLM-backed Hindsight operations.

## Root cause and correction

The previous Hindsight startup failed because the existing default C: pg0 tree contained a PostgreSQL data directory but no pg0 `instance.json`. Hindsight 1.3.2's embedded wrapper starts pg0 without a custom `data_dir`, so `PG0_DATA_DIR` did not relocate storage. Redirecting `USERPROFILE`/`LOCALAPPDATA` was ineffective. pg0's documented `PG0_HOME` and `PG0_INSTALLATION_DIR` settings were verified against the installed `pg0-embedded` distribution. Setting both before process startup created a new instance under the E: project data directory; `pg0 info`, the Hindsight health endpoint, and restart persistence all verified the configuration.

One later startup under restricted network permissions failed to initialize Hugging Face reranker metadata with Windows socket error 10013. Starting the local service with authorized network access completed model initialization; health and persistence tests then passed.

## Files and changes

- Added the UI-independent `hindsight_integration.py` adapter and `tests/test_hindsight_unit.py` mocked unit tests.
- Added `test_hindsight.py` for real API bank/retain/recall/error checks and the post-restart persistence check.
- Added `start_hindsight.ps1` and `stop_hindsight.ps1` with E: cache/storage paths and loopback binding.
- Added [HINDSIGHT_SETUP.md](HINDSIGHT_SETUP.md) and [HINDSIGHT_TEST_REPORT.md](HINDSIGHT_TEST_REPORT.md).
- Updated `.env.example` with verified pg0 settings; updated `.gitignore` for local secrets, data, caches, logs, and runtime files.
- Scanned the local Hindsight logs for credential patterns and redacted three generated database URIs from the earlier raw stdout log; no Groq key pattern was detected.
- No `.env` or API key was created. No changes were made to `ARCHITECTURE.md` or `IMPLEMENTATION_PLAN.md`.

## Remaining blockers and next step

1. Before LLM-backed extraction/reflection, add a valid provider credential locally and verify account quota/model access. Groq free-tier sufficiency is unknown and must not be assumed.
2. Band Desktop presence should be rechecked before the required hackathon demonstration.
3. Initialize/attach the repository before validating Git ignore behavior.
4. Phase 3.3 can now build the application integration/UI against the verified local Hindsight adapter; keep the LLM provider limitation visible in that work.

## Official references

- [Hindsight installation](https://hindsight.ai/oss/developer/installation)
- [Hindsight configuration](https://hindsight.ai/oss/developer/configuration)
- [Hindsight Python SDK](https://hindsight.ai/oss/sdks/python)
- [Hindsight models and Groq guidance](https://hindsight.ai/oss/developer/models)
- [pg0 official README](https://github.com/vectorize-io/pg0/blob/main/README.md)
