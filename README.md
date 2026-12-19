# Reality Check

Reality Check helps a team remember what it decided, why it decided it, what it expected, and what happened. When a new proposal arrives, the app asks Hindsight for relevant organizational memories and uses the returned evidence to challenge assumptions. SQLite keeps the exact decision and outcome ledger; it is not used as a substitute for Hindsight recall.

## Product flow

1. Record a decision, its reasoning, assumptions, expected result, metric, and target.
2. Save the structured record to SQLite and retain the narrative in Hindsight.
3. When an outcome is known, record the actual result, explanation, and lesson in SQLite and retain it in Hindsight.
4. Submit a new proposal. Reality Check recalls memories from Hindsight, screens unrelated results, and presents stored evidence separately from deterministic inferences and questions.

```mermaid
flowchart LR
  U[Team member] --> UI[Streamlit app]
  UI --> S[Decision service]
  S --> DB[(SQLite exact ledger)]
  S --> H[Hindsight API]
  H --> M[(Persistent memory bank)]
  H --> S
  S --> A[Evidence-based analysis]
  A --> UI
```

## Features

- Dashboard with target comparisons only for matching metric names, pending outcomes, lessons, and recent activity.
- Decision recording, search/filter/history, and outcome recording.
- Reality Check analysis using genuine Hindsight recall; the app clearly reports when memory is unavailable.
- Transparent deterministic analysis when no Groq key is configured.
- Idempotent synthetic demo story for the 30% adoption forecast / 8% outcome scenario.
- Persistent E: local SQLite and existing E: Hindsight pg0 data.

## Requirements

- Windows, Python 3.12, and the existing project virtual environment.
- Hindsight API 1.3.2 available at `http://127.0.0.1:8888` with the configured bank.
- A Groq API key is optional; without it, deterministic mode remains usable. Groq is not configured or live-verified in this workspace.
- Band Desktop/CLI 0.6.3 and its daemon are installed/running; Band account access is currently available. The configured `reality-check-codex` peer reports this project as its working directory. A read-only review request was dispatched, but the runtime failed before returning findings because its configured model is unsupported with the current ChatGPT account. Successful review completion is not verified. See `BAND_VERIFICATION_REPORT.md`.

## Start the application

Start the already-configured Hindsight service using the instructions in [HINDSIGHT_SETUP.md](HINDSIGHT_SETUP.md), if it is not already running. Do not start a second instance. Confirm its health first:

```powershell
Invoke-RestMethod http://127.0.0.1:8888/health
```

Then, from this project directory:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start_app.ps1
```

Open `http://127.0.0.1:8501`. The script binds Streamlit to loopback. Stop the foreground app with `Ctrl+C`; the app does not own or stop Hindsight.

To configure optional Groq, copy `.env.example` to `.env`, set only `GROQ_API_KEY` locally, and restart Streamlit. Never paste credentials into source, reports, screenshots, or Git. A Groq request is not required for the core demo.

## Three-minute demo

1. On Dashboard, initialize the synthetic story (safe to repeat; it does not duplicate records).
2. Open Reality Check and propose another onboarding feature with a 25% adoption target.
3. Point to the real Hindsight memory: 30% predicted, 8% recorded, onboarding visibility cause, and lesson.
4. Read the generated challenge and explain that the analysis is deterministic, grounded in retrieved memory, and not an LLM output.
5. Use Decision History or Record Outcome to show the structured ledger.

Full script and a truthful service-outage backup are in [FINAL_DEMO_SCRIPT.md](FINAL_DEMO_SCRIPT.md).

## Tests and checks

All temporary test artifacts should remain on E:.

```powershell
$env:TEMP = 'E:\pip-temp'
$env:TMP = 'E:\pip-temp'
$env:PIP_CACHE_DIR = 'E:\pip-cache'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe .\run_mvp_integration.py
.\.venv\Scripts\python.exe -m pip check
```

The Streamlit AppTest in the suite submits the signature proposal through the real Hindsight API. For safety, run it with `SQLITE_PATH` pointing to an audit database and `HINDSIGHT_BANK_ID` set to an audit bank preloaded with the onboarding failure; otherwise it uses the configured application ledger/bank. See `MANUAL_TEST_GUIDE.md`. `run_mvp_integration.py` targets the configured application database and bank and writes one stable synthetic verification decision/outcome; it is not an isolated check.

## Data, privacy, and limitations

- SQLite: `data\reality_check.db`; Hindsight storage: `data\hindsight-pg0\...` on E:.
- `.env`, databases, logs, caches, and virtual environments are excluded by `.gitignore`.
- Keep both services on `127.0.0.1`; never expose the local API to a public network.
- Hindsight provider `none` can return broad results. A lexical topic-overlap screen reduces unrelated comparisons, but it is not semantic relevance scoring and can miss paraphrases.
- Deterministic numeric comparisons require the same normalized metric label. Causes and lessons are stored user/team records, not independently proven causality.
- Groq generation, key validity, quota, and account model access are untested because no credential is configured.
- Band is installed and the Reality Check Codex agent's working directory is verified. One read-only review task was dispatched but failed before producing a result because of an unsupported runtime model. Manual model selection and a successful retry are still needed; see `BAND_VERIFICATION_REPORT.md`.

## References and materials

- Official Hindsight repository: [vectorize-io/hindsight](https://github.com/vectorize-io/hindsight)
- Architecture: [ARCHITECTURE.md](ARCHITECTURE.md)
- Technical article draft: [TECHNICAL_ARTICLE_DRAFT.md](TECHNICAL_ARTICLE_DRAFT.md)
- Final report and readiness checklist: [FINAL_PROJECT_REPORT.md](FINAL_PROJECT_REPORT.md), [FINAL_SUBMISSION_CHECKLIST.md](FINAL_SUBMISSION_CHECKLIST.md)
- Band verification: [BAND_VERIFICATION_REPORT.md](BAND_VERIFICATION_REPORT.md)
- GitHub publication checklist: [GITHUB_PUBLICATION_CHECKLIST.md](GITHUB_PUBLICATION_CHECKLIST.md)

