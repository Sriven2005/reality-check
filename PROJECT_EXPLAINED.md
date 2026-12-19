# Reality Check — How the Project Works

## The problem

Founders and product teams make decisions based on forecasts and assumptions, but the result and lesson are often forgotten by the time a similar decision comes around. Reality Check keeps the evidence from an earlier decision available when a new proposal is reviewed.

## Who uses it

The MVP is aimed at startup founders, product managers, team leaders, and other business decision-makers. It is a local, single-workspace prototype; it does not have sign-in or organization separation.

## Actual architecture

- `app.py`: Streamlit screens and form handling.
- `reality_check/services.py`: validates decisions/outcomes, sequences SQLite and memory operations, constructs proposals, and seeds synthetic demo records.
- `reality_check/database.py`: SQLite schema, relations, query helpers, duplicate handling, dashboard calculations, and memory-sync state.
- `reality_check/memory.py`: creates/verifies the configured bank, formats decision/outcome narratives, calls the adapter, and retries failed events.
- `hindsight_integration.py`: thin wrapper around `hindsight-client` 1.3.2 methods for bank, retain, and recall requests.
- `reality_check/analysis.py`: deterministic evidence extraction/relevance screening/comparison and optional Groq call.

The Streamlit process runs on `127.0.0.1:8501`; the Hindsight API runs on `127.0.0.1:8888`. Hindsight’s pg0 storage and the SQLite database are under the project’s E: `data` directory.

## What happens when a decision is submitted

1. The user enters a title, description, category, date, reasoning, assumptions, expected outcome, metric, target value, and favorable direction.
2. `DecisionService` validates required text, assumptions, date, direction, and finite numeric value.
3. SQLite writes the exact decision with a unique submission key. Duplicate form submission returns the existing row rather than adding a second decision.
4. Before the new event is retained, the service asks Hindsight to recall relevant earlier memories. This order prevents a just-submitted proposal from becoming its own past evidence.
5. Returned Hindsight records are screened by lexical topic overlap. The UI shows the returned evidence and labels inferences/questions separately.
6. The service retains the new decision narrative in Hindsight with a stable document identifier. SQLite records whether the event is synced, failed, or pending.

If Hindsight recall fails, the UI says that memory was not checked and does not claim a memory-informed recommendation. If retain fails, the exact decision remains in SQLite and the unsynced event can be retried.

## What SQLite stores

SQLite is the exact operational ledger in `data/reality_check.db`. Tables hold decisions, linked outcomes, saved analyses, and memory events/sync status. The decision row keeps the forecast; the outcome is a separate linked row. This makes it possible to show that a 30% prediction stayed 30% after an 8% actual result was recorded.

## What Hindsight stores and why

Hindsight is the persistent contextual memory, not the source for exact dashboard counts. The app retains labelled narratives for a decision and for its later outcome/lesson. The Hindsight API/client returns memory text and source identifiers when asked to recall.

When a proposal is assessed, Reality Check sends the title, description, metric, target, and assumptions as a recall query. It uses actual returned Hindsight text as historical evidence. It does not use a SQLite search and call it memory retrieval.

## How analysis is generated

The present configuration has no Groq credential and uses **deterministic evidence-based analysis**, not an LLM answer. The analyzer:

- Extracts explicit stored decision, prediction, actual, root cause, and lesson fields from recalled text.
- Joins events only when the parsed decision titles match.
- Compares numbers only when metric labels match after normalization and uses the stored favorable direction.
- Requires meaningful lexical overlap before calling an assumption repeated.
- Labels a recorded root cause as the explanation in the record, not proven causation.
- Produces a risk signal, challenge, and questions from the recalled facts.

An optional Groq-compatible path exists in code, but it has not been tested and is not required by the supplied problem statement. No LLM-generated response is currently displayed.

## Outcome and lesson workflow

From **Record outcome**, a user selects a decision and enters the observed result, actual metric/value, explanation, and lesson. The app stores the new outcome in SQLite, changes status, and retains a separate outcome/lesson narrative in Hindsight. It does not overwrite the original expected value. A later proposal can recall both the forecast and result.

## Verified example

In isolated E: audit data, the actual UI recorded a 30% adoption prediction, 8% result, poor onboarding visibility as the recorded cause, and a lesson about feature discovery. A later proposal targeting 25% recalled those Hindsight events and asked what evidence showed the visibility issue had been addressed. A Mars oxygen telemetry proposal received raw Hindsight matches but no record passed the app’s relevance screen; the app made no historical comparison.

## What is implemented versus not

**Implemented and tested:** five Streamlit sections; SQLite decisions/outcomes; Hindsight bank and real retain/recall; deterministic analysis; no-history/unrelated-history messaging; error wrapping; duplicate handling; retryable failed memory events; isolated audit test path.

**Not implemented or not verified:** authentication/multi-tenancy; live business metric integrations; model training/adaptive weights; a semantic relevance score; Groq connectivity/quota/generation; actual Band collaboration; public GitHub publication; public articles/social posts/video; human judge demo; production load/security audit.

## Limitations

Hindsight in `none` provider mode can return broad results. The current lexical overlap screen is transparent but not semantic ranking: it can miss paraphrases or allow a weak topic match. Event grouping uses exact decision title, so reusing a title can be ambiguous. Numeric comparability depends on consistent metric naming. The risk threshold is a simple demo heuristic, not a validated business-risk model. Demo records are synthetic and no real customer impact has been established.
