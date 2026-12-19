# Reality Check — Implementation Plan

**Status:** Proposed for approval; planning only.  
**Target window:** 180 minutes.  
**Companion documents:** [Architecture](ARCHITECTURE.md), [Repository audit](REPOSITORY_AUDIT.md).

## 1. Delivery objective

Deliver a local Windows MVP that saves decision history, prediction metrics, later outcomes and lessons; retrieves relevant Hindsight memories before challenging a new proposal; and demonstrates a visible forecast-versus-result comparison. Band Desktop must be used for the coding-agent collaboration workflow required by the hackathon brief.

## 2. Scope boundaries

### In scope

- Python + Streamlit interface.
- SQLite operational ledger with Hindsight sync state.
- Official Hindsight API and Python client with embedded `pg0` storage.
- Groq for Hindsight memory extraction and recommendation generation, subject to quota.
- Decision submission, history/detail, outcome capture, recall evidence, and recommendation panel.
- One demo bank and seeded demo scenario.
- Local-only Windows startup workflow and safe environment configuration.
- Band Desktop workflow documented/used during the hackathon build.

### Out of scope

- Production cloud deployment, authentication, multi-tenant enforcement, SSO, role management, payments, external integrations, custom model training, advanced dashboards, and importing real company data.
- MOSS, Covex Neuron, Hyperswitch, OTel, or Likely integrations.
- Public exposure of the local API or database.

## 3. Prerequisites and first gate (0–20 minutes)

Before spending the build window:

1. Confirm Python 3.11/3.12, Git, and a working Windows terminal are available.
2. Confirm Band Desktop is installed/signed in and the hackathon's required collaboration workflow is understood from the full problem statement.
3. Confirm a Groq API key has sufficient paid-tier/quota access for Hindsight retain calls. Official docs warn that a retain call may need ~64k tokens versus 8k tokens/minute on the free tier.
4. Confirm `hindsight-api` and `hindsight-client` current releases/install compatibility from official docs; pin versions in the eventual dependency manifest.
5. Decide the backup model/provider immediately if Groq quota is insufficient; preserve Hindsight as mandatory.

**Gate:** Do not proceed to UI polish until the local Hindsight server starts, a bank can be created, and a small retain/recall exchange works. If native Windows install blocks this first gate, switch to the documented Docker Desktop + WSL2 path.

## 4. Time-boxed build sequence

| Phase | Time | Work | Exit condition |
|---|---:|---|---|
| A. Runtime setup | 0–25 min | Create Python environment, configure secrets locally, start Hindsight API + `pg0`, create the Reality Check bank, confirm provider and client connection | Server is reachable on localhost; bank exists; a sample memory can be retained and recalled |
| B. Ledger and memory events | 25–60 min | Define SQLite decision/assumption/prediction/outcome/event tables; implement decision submission and labelled Hindsight retain; add sync state/retry affordance | Submitted decision is visible after restart and its memory event is synced or visibly pending |
| C. Recall-first recommendation | 60–105 min | Implement proposal form flow: Hindsight recall, then Groq generation using only returned evidence; render evidence, challenge, and uncertainty separately | Recommendation cannot be generated as memory-backed unless recall was attempted; evidence card matches returned memories |
| D. Outcome tracking | 105–135 min | Add decision detail and outcome/lesson form; append immutable outcome memory event; update status without mutating predictions | A user can enter actual result and lesson; original prediction remains intact |
| E. Demo story and interface | 135–160 min | Seed one historical decision via app flow; record a realistic outcome; submit a related proposal; polish labels and before/after panel | A clean demo sequence proves how a prior result changes the new challenge |
| F. Stabilization | 160–180 min | Walk the demo path manually, resolve one highest-impact defect, verify `.env` is local/ignored, confirm both services restart and retain data | Demo is repeatable; no real secret is in tracked content; persistence is visible |

The audit's broader estimate was 130–195 minutes. This schedule aims for the lower range and accepts only the core happy path. Do not broaden features if setup or Groq takes longer.

## 5. Implementation details by milestone

### Milestone 1 — Hindsight first

- Start `hindsight-api` locally with `pg0` and Groq provider variables.
- Use `hindsight-client` and a fixed demo bank ID.
- Create the bank with a mission focused on retaining decisions, assumptions, forecasts, outcomes, and lessons.
- Choose/configure an available Groq model only after confirming current account availability.
- Verify memory survives a server restart before moving on.

### Milestone 2 — Exact decision lifecycle

- Store exact form values in SQLite.
- Required decision fields: title, proposal/context, selected action, owner/date, one or more assumptions, and one or more prediction metrics.
- Required prediction fields: metric, baseline, expected value or direction, unit, measurement window, target date.
- Statuses: `proposed`, `monitoring`, `partial_outcome`, `outcome_recorded`, `memory_sync_pending`, `memory_sync_failed` (sync state may be tracked separately from lifecycle status).
- Compose clear labelled narratives for `decision`, `assumption`, `prediction`, `outcome`, and `lesson`; preserve original prediction text after outcome entry.
- Use stable event/document IDs and maintain retryable Hindsight sync state. Do not rely on a dual-database atomic transaction.

### Milestone 3 — Evidence-backed challenge

- Recall query includes proposal text, key assumptions, domain, and the proposed metrics.
- Keep the recall result in the request context and display the memory text/date/decision identifier returned by Hindsight.
- Groq response sections: `similar_experiences`, `repeated_assumptions`, `prediction_vs_actual`, `risks`, `challenge_question`, `uncertainty`.
- Add an explicit instruction to say “no relevant historical evidence found” when recall is empty and avoid fabricated past events.
- If Hindsight is unavailable, show an error/retry state; do not silently substitute a generic Groq-only recommendation.

### Milestone 4 — Outcome and lesson capture

- Show open decisions with target dates and predicted metrics.
- Let users record each actual value, measurement window/date, outcome note, and lesson.
- Save outcome event to SQLite, retain an additional Hindsight event, and show sync status.
- New recommendations should recall both prior predictions and outcomes so the user can see where expectations diverged.

### Milestone 5 — Band workflow and demo

- Use Band Desktop in the manner specified by the full hackathon statement for agent collaboration and handoff. Avoid inventing additional product integration if the brief only requires the desktop environment.
- Demo path: create seed decision → retain decision/assumptions/prediction → add its outcome/lesson → submit related new proposal → display recalled record and evidence-grounded challenge.
- Use fictional business data. Avoid personal, customer-identifiable, or confidential production records.

## 6. Manual acceptance walkthrough

1. Launch Hindsight and the app from a clean terminal.
2. Submit a prior decision with a quantitative prediction and assumption.
3. Restart the app and confirm the ledger record remains visible.
4. Record an outcome that differs from the prediction and add a lesson.
5. Confirm the predicted value is still displayed separately from the actual value.
6. Submit a new proposal sharing an assumption or metric with the historical decision.
7. Confirm Hindsight recall is invoked and the UI displays the matching historical evidence.
8. Confirm the challenge references the retrieved outcome, or explicitly says it found no relevant history.
9. Stop and restart the Hindsight service; confirm the bank's memories remain available.
10. Confirm local `.env` contains no placeholder left in use, real secrets are not displayed, and Band Desktop workflow requirement is satisfied.

## 7. Risk responses and fallback order

| Risk | Response |
|---|---|
| Groq free-tier rate limit blocks retain | Confirm paid quota before build; if unavailable, choose a different Hindsight-supported provider with valid credentials while keeping Groq optional |
| Native Hindsight package setup is slow | Switch to the documented Docker Desktop + WSL2 setup; keep app/client on Windows if reachable over localhost |
| Hindsight extraction misses metric details | Preserve exact values in SQLite and in explicit labelled event text; use the displayed ledger for exact figures and Hindsight recall for relevant experience |
| Groq response has unsupported claim | Render retrieved evidence separately; prompt to report uncertainty; never present model-only claims as Hindsight facts |
| Hindsight retain fails after SQLite save | Mark event pending/failed, expose retry, and prevent the UI from implying that the memory is already searchable |
| Time runs short | Preserve sequence: Hindsight retain/recall → decision form → evidence-backed challenge → outcome capture → visual polish |
| Band problem statement requires more than agent coordination | Re-read the full prompt and reserve the final workflow around its explicit deliverable before implementation; keep application runtime independent |

## 8. Approval boundary

This plan authorizes no implementation by itself. After approval, implementation should begin with Milestone 1 and stop at the first Hindsight/Groq setup blocker to apply the stated fallback. No service should be deployed publicly and no external account should be modified as part of this local MVP.
