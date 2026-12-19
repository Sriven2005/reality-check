# Reality Check — MVP Architecture

**Status:** Implemented local Streamlit application with a SQLite decision/outcome ledger, persistent Hindsight memory, and optional Groq-assisted analysis.  
**Decision basis:** [Repository audit](REPOSITORY_AUDIT.md), Windows development environment, roughly three hours available, Hindsight mandatory, Band Desktop compulsory per the supplied hackathon brief, Groq preferred.

## 1. Product objective

Reality Check should turn prior decisions into usable evidence. It captures what the team chose, why it chose it, what it expected to happen, and what happened. Before a new recommendation is shown, the application retrieves related history from Hindsight and makes the evidence visible beside the generated challenge.

The demo must make the memory effect obvious: a prior decision has an assumption, a predicted metric, an observed result, and a lesson; a new similar proposal then receives a challenge grounded in that record.

## 2. Architecture decisions

| Concern | MVP decision | Reason |
|---|---|---|
| User interface | Python + Streamlit | Fastest path to a usable local decision form and evidence display |
| Operational decision ledger | SQLite | Stores exact structured fields and lifecycle state for list/detail screens |
| Long-term decision memory | Hindsight API + embedded `pg0` | Required memory system; persistent semantic/experience retrieval |
| Hindsight client | Official Python `hindsight-client` HTTP client | Current typed client with documented retain/recall/reflect operations |
| Recommendation generation | Groq using an OpenAI-compatible Python client | Preferred provider; only retrieved Hindsight evidence is passed to the challenge prompt |
| Runtime | Two local processes on Windows, bound to localhost | Clear service boundary; no deployment platform or container requirement |
| Hackathon coordination | Band Desktop | Required by the supplied brief; used for the permitted development workflow, not as an app dependency |

Use official Hindsight upstream package/releases. The supplied fork is identified as an upstream fork, but its commit differences were not verified in the audit. Do not integrate MOSS, Covex Neuron, Hyperswitch, OTel, or Likely in the MVP.

## 3. High-level component diagram

```mermaid
flowchart LR
    U[Founder / PM / team lead] --> UI[Streamlit UI]
    UI --> DB[(SQLite decision ledger)]
    UI --> HS[Hindsight Python client]
    HS --> API[Hindsight API on localhost:8888]
    API --> MEM[(Hindsight pg0 memory store)]
    API --> GQ[Groq API for Hindsight extraction]
    UI --> GQ2[Groq API for recommendation]
    UI --> B[Band Desktop for hackathon agent workflow]
```

SQLite and Hindsight have distinct responsibilities. SQLite is the exact operational record used to display decisions, assumptions, metric targets, outcome status, and IDs. Hindsight is the durable memory and the source of evidence retrieved before recommendations. The UI must not generate a historical challenge from SQLite alone when Hindsight recall failed.

## 4. Services and boundaries

### Streamlit application

Responsibilities:

- Capture a decision proposal, rationale, assumptions, and measurable expected outcomes.
- Save exact values and lifecycle status in SQLite.
- Convert each event into a compact, clearly labelled narrative and retain it in Hindsight.
- Recall relevant historical memories before calling Groq for a challenge.
- Display retrieved evidence separately from the model's interpretation.
- Accept an observed result and lesson later, append them as new Hindsight events, and update the SQLite lifecycle.

The app should surface Hindsight/API failures visibly. A memory-dependent recommendation must not silently fall back to an ungrounded generic answer.

### Hindsight

Run the official `hindsight-api` on Windows with the embedded `pg0` database for the local MVP. It owns extracted persistent memories and the retrieval operations. Use the official Python client package `hindsight-client` and current documented methods:

- `client.create_bank(bank_id=..., name=..., mission=...)`
- `client.retain(bank_id=..., content=..., context=..., document_id=..., metadata=...)`
- `client.recall(bank_id=..., query=..., budget="mid")`
- Optionally `client.reflect(...)` if direct synthesis is preferred after the first evidence-cited version works.

Create one fixed bank for the single-user/team demo, e.g. `reality-check-demo`. In a multi-tenant product, use one isolated bank per organization and enforce authorization before any bank operation. Do not share the demo bank across unrelated customers.

Hindsight retains decision and outcome events separately. Use stable IDs in both narrative and `document_id`/metadata. A target prediction must remain explicitly described as a prediction even after the actual outcome is known.

### SQLite ledger

Use a local file, e.g. `data/reality_check.db`. Minimal tables:

- `decisions`: `decision_id`, title, proposal, context, chosen action, owner, created date, status, `hindsight_sync_status`.
- `assumptions`: assumption text, confidence/evidence note, associated decision ID.
- `predictions`: metric name, baseline, expected value/direction, unit, measurement window, target date.
- `outcomes`: prediction ID, actual value, measured date/window, notes, lesson.
- `memory_events`: event ID, decision ID, event type, Hindsight document ID, sync state, error summary, created time.

Use SQLite only for exact forms and lifecycle display. Its rows are not a second semantic retrieval implementation.

### Groq

Use Groq in two roles:

1. Hindsight's configured LLM provider for retaining/extracting memory.
2. The app's recommendation-generation call, whose prompt contains the new proposal and only the relevant memories returned by Hindsight.

The app must ask for structured output with: repeated assumptions, comparable historical decisions, predicted-versus-actual evidence, risks, a challenge/question, and uncertainty. Include memory IDs/dates in the prompt and show the cited recalled snippets in the UI. Treat model citations as references to the provided evidence, not as proof that an uncited memory exists.

Official Hindsight docs currently list Groq's default model as `openai/gpt-oss-120b`; treat the model as configurable and confirm account availability. The docs estimate a retain operation may use about 64k tokens, while Groq's free tier is listed at 8k tokens/minute. A paid tier or another supported provider may be necessary. Do not discover quota problems late in the demo build.

## 5. Data and event lifecycle

Each decision has one or more independent memory events:

1. **Decision event:** proposal, date, owner/context, chosen action.
2. **Assumption event(s):** causal belief, confidence, and evidence source.
3. **Prediction event(s):** metric, baseline, target/direction, unit, and measurement window.
4. **Outcome event(s):** actual metric, measured date/window, and comparison with the prediction.
5. **Lesson event:** what the team learned and how it should affect future choices.

For MVP simplicity, package decision + assumptions + predictions into one retain call after saving the ledger record. Package outcome + lesson into a later retain call. Give each event a stable unique ID; do not overwrite the original prediction when an outcome is entered.

### Write and sync behavior

Use SQLite as the exact operational ledger and Hindsight as a memory projection. A save flow should:

1. Validate and persist the structured record to SQLite.
2. Call Hindsight retain with a labelled narrative and stable event/document ID.
3. Mark the ledger event `synced` only after a successful response; otherwise mark it `pending/failed`, keep the exact saved fields, and show a retry action.
4. Block a memory-dependent recommendation if the relevant new/old events are pending, or clearly disclose that its memory may be incomplete.

This handles the non-atomic boundary between SQLite and Hindsight without claiming a transaction spans both stores. Recommendation-generation responses need not be retained as business facts; optionally save the final recommendation and supporting memory IDs as an app record for the demo audit trail.

## 6. Main interaction flows

### Submit a decision and get a challenge

1. User enters decision/proposal, rationale, assumptions, and expected metrics.
2. App saves the structured record and retains its memory event(s).
3. App calls Hindsight recall using the proposal plus assumptions/metrics as the search query.
4. App sends the proposal and recalled evidence to Groq.
5. UI shows: **Historical evidence**, **What repeated**, **Prediction/outcome comparison**, **Challenge**, and **Unknowns**.
6. If no relevant evidence is found, the UI says so and asks the model not to fabricate history.

### Record an outcome

1. User opens a decision whose measurement window is due.
2. User records actual values, measurement date/window, notes, and lesson.
3. App stores an immutable outcome event in SQLite and retains an outcome/lesson event in Hindsight.
4. Decision status moves from `monitoring` to `outcome_recorded` (or `partial_outcome` when not all predictions are measured).

### Demo path

Seed one historical decision through the same UI/data path, then record its outcome and lesson. Submit a new proposal with an overlapping assumption or metric. The visible before/after is the recommendation panel showing the prior forecast versus actual outcome and explaining what that means for the new proposal.

## 7. Failure and security behavior

- Hindsight unavailable: allow viewing/editing ledger records, but disable or label recommendations as unavailable; do not produce a faux memory-informed answer.
- Groq unavailable/rate limited: keep submitted decision/outcome events stored and sync them when possible; show a retryable error for generation.
- SQLite failure: do not claim a decision or outcome was saved.
- Hindsight retain failure: preserve SQLite record and mark memory event pending/failed for retry.
- Keys: keep `.env` local and ignored; `.env.example` contains placeholders only. Hindsight's key belongs to the Hindsight server process; Groq key for app calls belongs to the app process. They may be the same account key, but never paste a real value into committed files.
- Network: bind Hindsight and Streamlit to localhost for the demo. Do not expose ports publicly. Keep customer-identifying or sensitive data out of prompts and seed data.
- Backups: retain the SQLite file and Hindsight `pg0` directory together for a recoverable local demo. Do not put actual keys or private business records in screenshots.

## 8. Windows runtime configuration

- Windows 10/11 x64; Python 3.11/3.12; Git.
- Python virtual environment for app, Streamlit, `hindsight-client`, SQLite driver (standard library), Groq SDK, and dotenv loading.
- Separate Hindsight server process: `hindsight-api` with `HINDSIGHT_API_LLM_PROVIDER=groq`, `HINDSIGHT_API_LLM_API_KEY`, and optional model setting. Embedded `pg0` data is persisted under the documented user data directory.
- App process: `HINDSIGHT_URL=http://localhost:8888`, `HINDSIGHT_BANK_ID=reality-check-demo`, Groq API key/model, and SQLite path.
- The server must receive its Hindsight provider settings in its own process environment. Loading `.env` into the Streamlit process does not automatically configure an independently launched server; the implementation should provide one clear PowerShell startup workflow that loads the same local `.env` before starting both processes.
- Docker Desktop + WSL2 is a documented fallback if native Windows package resolution fails. Do not add Docker as the default until setup proves it is needed.

## 9. MVP acceptance criteria

- User can submit a decision with at least one assumption and one quantified prediction.
- The decision survives an app restart in the SQLite ledger and is retained in the Hindsight bank.
- User can record an actual outcome and lesson later without changing the stored prediction.
- A new proposal triggers Hindsight recall before Groq generation.
- The UI shows retrieved memory evidence separately from generated interpretation and makes the historical prediction/outcome visible.
- If Hindsight recall fails or yields no evidence, the UI says so and does not claim a memory-backed recommendation.
- Band Desktop is used for the required hackathon coding-agent collaboration workflow; no Band runtime coupling is added to the shipped app.

## 10. Deferred scope

Authentication/multi-tenancy, cloud deployment, team roles, connectors, automated metric ingestion, advanced analytics, custom taxonomies, Hindsight knowledge banks/templates, notifications, payments, local model hosting, fine-tuning, and production monitoring are out of scope for the three-hour MVP.
