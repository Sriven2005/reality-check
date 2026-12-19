# Manual and Integration Test Guide

This guide separates checks against the existing demo data from checks against the isolated audit data created during the 19 December 2026 audit. Keep Hindsight and Streamlit on loopback. Do not point tests at production/customer data.

## Current service state verified

- Hindsight: `http://127.0.0.1:8888`, healthy, bank `reality-check-demo` reachable.
- Streamlit: `http://127.0.0.1:8501`, health `ok`.
- E: Hindsight data: `data\hindsight-pg0\home\instances\hindsight\data`.
- Main SQLite: `data\reality_check.db`.
- Isolated audit banks: `reality-check-audit-20261219`, `reality-check-ui-flow-20261219`.
- Isolated audit ledgers: `data\audit-tests\reality_check_audit.db`, `data\audit-tests\reality_check_ui_flow.db`.

Audit files/banks are intentionally retained and ignored by Git. Do not delete them as cleanup; the main database and Hindsight store must not be reset for a test.

## Verify current services

From PowerShell in the project root:

```powershell
Set-Location 'E:\My Projects\RealityCheck'
Invoke-RestMethod http://127.0.0.1:8888/health
Invoke-RestMethod http://127.0.0.1:8501/_stcore/health
```

If Hindsight is not running, first confirm port 8888 is free, then use the project’s E:-isolated script; do not launch a competing instance:

```powershell
Set-Location 'E:\My Projects\RealityCheck'
Invoke-RestMethod http://127.0.0.1:8888/health
.\start_hindsight.ps1
```

This script sets `PG0_HOME` and `PG0_INSTALLATION_DIR` under the project E: drive. The corresponding clean stop script is `.\stop_hindsight.ps1`; it stops pg0 before the API. Do not use a raw pg0 command without setting the same E: variables.

## Run automated suite safely

The suite contains an AppTest that submits a live signature proposal. It uses the database and bank selected by the app’s environment. Use the audit-only values, not the main app configuration:

```powershell
$env:TEMP = 'E:\pip-temp'
$env:TMP = 'E:\pip-temp'
$env:PIP_CACHE_DIR = 'E:\pip-cache'
$env:SQLITE_PATH = 'data/audit-tests/reality_check_audit.db'
$env:HINDSIGHT_BANK_ID = 'reality-check-audit-20261219'
```

Then run:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The successful run recorded 27 tests passed. The AppTest may append another synthetic proposal to this isolated ledger/bank each time it succeeds; it never needs to touch `data\reality_check.db` when these environment variables are set.

Dependency verification:

```powershell
.\.venv\Scripts\python.exe -m pip check
```

Last result: no broken requirements.

## Reproduce the UI signature flow

For an interactive replay using isolated records, set:

```powershell
$env:SQLITE_PATH = 'data/audit-tests/reality_check_ui_flow.db'
$env:HINDSIGHT_BANK_ID = 'reality-check-ui-flow-20261219'
$env:APP_PORT = '8502'
```

Then run:

```powershell
.\start_app.ps1
```

Open `http://127.0.0.1:8502`.

The retained audit scenario is already present. To show actual writes live, add a new, clearly synthetic decision via **Record decision**, give it a metric/target and assumption, then use **Record outcome** to enter a result, cause, and lesson. Confirm the UI reports Hindsight retain success. In **Reality check**, propose another onboarding feature with 25% adoption and inspect returned evidence/challenge. Use a Mars oxygen telemetry proposal to confirm unrelated raw matches do not appear as supporting facts. The audit database/bank may accumulate additional audit-only records.

Stop this separate app with `Ctrl+C`. The existing app on 8501 remains untouched.

## Restart and persistence procedure

The audit verified this actual sequence:

1. Check `/health` and ensure E: paths in the project start script.
2. Retain an audit decision/outcome/lesson in the isolated bank.
3. Run `.\stop_hindsight.ps1`.
4. Run `.\start_hindsight.ps1` and wait for `healthy` / `database=connected`.
5. Recall the onboarding experience again; the 30% forecast, 8% outcome, visibility cause, and lesson were returned after restart.
6. Open the audit SQLite through a new `Database` instance or a new Streamlit process and verify the decision/outcome remain.

Do not stop Hindsight during a live judge demo. The existing user app on 8501 was left running during the audit.

## Error/edge-case coverage

- Empty or malformed fields and duplicate submissions: covered by unit tests.
- Invalid Hindsight bank, empty memory, and unavailable loopback port: tested against the real adapter; safe error types returned without credential text.
- Retry: an audit-only retain was failed on a closed port, stored as failed, synced through the live API using `sync_pending()`, then recalled.
- Hindsight unavailable in UI: UI reports recall failure and generates no memory-backed recommendation. Unit tests cover adapter/service failure; do not intentionally stop the service while the main app is handling user data.

## Real integration script caveat

`run_mvp_integration.py` points at the configured app bank and main SQLite and writes a stable synthetic integration decision/outcome. It is not isolated, even though the record is idempotent. The audit instead used separate bank/database pairs above. Do not run the main integration script if the intention is to keep `reality_check.db` and `reality-check-demo` unchanged.
