# How Hindsight Changed Our Next Product Decision

[Author edit before publication: replace this note with one accurate first-person sentence about your role on the project. Keep only work and observations you personally experienced.]

## The forecast we did not want to forget

A product decision can look reasonable when the team makes it and still miss badly in production. The more useful question is not only whether the forecast was wrong, but whether the team can find that miss when a similar proposal comes back.

We built Reality Check around that loop. The example is deliberately concrete: a startup expects a new onboarding feature to reach 30% adoption. The recorded outcome is 8%. The team records poor visibility during onboarding as the cause and notes that making a feature available does not guarantee that users discover it. Later, someone proposes another feature with a 25% adoption target.

A blank-slate assistant can discuss adoption in general. Reality Check should have a more specific response: it should recall the earlier decision and ask what has changed since that 8% result. That difference is the reason we made persistent memory central to the design.

## A ledger cannot do memory's job

We use SQLite for exact records. A decision row stores its title, description, category, date, reasoning, assumptions, expected outcome, metric, target value, and target direction. An outcome is a separate row linked to that decision. It stores the measured result, actual metric and value, the explanation recorded by the team, and its lesson.

Keeping the forecast and outcome separate matters. If a decision predicted 30 and later measured 8, the database must preserve both values. Updating the forecast field to 8 would erase the evidence that the original decision missed its target. SQLite is also useful for exact questions: which decisions are awaiting outcomes, what was the recorded value, and which outcome belongs to this decision?

But structured queries are not the same as contextual recall. The old decision may be described as “feature adoption,” while a new proposal asks about “activation during setup.” A query against exact titles or values will not necessarily find the connection. Reality Check sends narrative events to Hindsight and uses Hindsight's recall operation to bring back context for the proposal. The ledger and memory bank have different responsibilities.

## Recall before retaining the new proposal

The ordering of operations is intentional. When someone submits a new decision, Reality Check writes its exact record, asks Hindsight for earlier context, analyzes the returned evidence, and then retains the new decision. If it retained first and recalled second, the new proposal could appear as its own historical evidence.

The service implements that ordering directly:

    evidence = self.memory.recall(self._decision_query(decision))
    analysis = analyze_proposal(
        title=decision["title"], proposal=decision["description"],
        assumptions=decision["assumptions"], metric=decision["expected_metric"],
        expected_value=decision["expected_value"], direction=decision["expected_direction"],
        evidence=evidence, api_key=self.groq_key, model=self.groq_model,
    )

The Hindsight adapter calls the official Python client. It sends the configured bank, query, recall budget, and chunk option:

    return self._client.recall(
        bank_id=self.bank_id,
        query=query,
        budget=budget,
        include_chunks=True,
    )

A later outcome is not an edit to the decision narrative. Reality Check stores it as a linked outcome and retains a separate memory event containing the original forecast, actual value, explanation, and lesson. That preserves the relationship while allowing recall to retrieve both sides of the experience.

The integration test for the onboarding example used real Hindsight retain and recall calls. It stored the 30% prediction, 8% outcome, visibility explanation, and lesson, then submitted a later 25% proposal. The returned evidence included the earlier decision and outcome, and the analysis asked what evidence showed that the visibility problem had been addressed. We verified that flow in an isolated audit bank and database so the audit did not rewrite the existing demo ledger.

## Evidence first, inference second

Reality Check presents recalled records separately from its inferences and questions. The prediction, result, cause, and lesson are facts about what the team recorded. They are not independent proof that poor visibility caused the low adoption. The analysis labels that cause as the explanation in the record.

The deterministic analyzer only compares forecast and outcome numbers when their normalized metric names match. It also uses the recorded favorable direction when deciding whether a target was missed. If Hindsight returns unrelated text, the app applies a lexical relevance check and excludes it from the supporting facts. In a test, a Mars oxygen telemetry proposal received broad raw results from Hindsight, but none passed the application's relevance screen. The UI said no historical comparison was made rather than inventing one.

This protection has limits. Lexical overlap is not semantic ranking. It may miss a paraphrase that uses different words or accept a weak match that shares topic terms. Hindsight in the current no-provider setup can return broad memories, so the relevance screen is a guardrail, not a calibrated confidence score. We keep those limitations visible rather than presenting a numeric confidence level that the system cannot justify.

When Hindsight is unavailable, the application must not claim it checked memory. The exact decision can still be written to SQLite with a visible sync state, and a failed memory event can be retried. But the app does not quietly replace recall with a database search and call it Hindsight. The recommendation depends on actual retrieved evidence; if that evidence cannot be retrieved, the user needs to know.

## Why we did not make the model the source of truth

The current workspace has no configured Groq credential. Reality Check therefore uses a deterministic analysis path and labels it as such. The rule-based layer extracts fields from recalled text, compares like-named metrics, and creates a challenge and follow-up questions. It is not described as an LLM-generated answer.

That choice keeps the central behavior testable. The memorable part is not a fluent paragraph. It is that the 25% proposal is considered alongside the retrieved 30% forecast, the 8% result, and the recorded onboarding lesson. A language model could help interpret more varied narratives later, but it should be grounded in retrieved evidence and prevented from inventing past events. We have not verified Groq connectivity, quota, or model availability in this project, so this draft makes no claim that it has.

## Lessons from the implementation

First, preserve the forecast as an immutable historical fact and record the outcome separately. Otherwise, the product destroys the very comparison it is meant to make.

Second, query memory before adding the current proposal. The order prevents self-evidence and makes the analysis easier to explain.

Third, distinguish stored claims from verified facts. A team's recorded cause is useful context, but it is still a claim until supported by more evidence.

Fourth, make failure visible. A memory service outage should produce an honest warning, not a generic answer that looks memory-informed.

Fifth, keep the retrieval safeguard modest and inspectable. A lexical filter can reduce obviously unrelated results, but it cannot prove semantic relevance. We should improve it only with measured examples, not by inventing a confidence score.

## What this system can and cannot claim

Reality Check is a local MVP for founders, product managers, and team leaders. It has a Streamlit interface, a SQLite decision ledger, and persistent Hindsight memory. Automated tests and a real integration flow verify the signature scenario. Its demo records are synthetic; there has been no customer study, no production-scale evaluation, and no measured improvement in business outcomes.

It does not train model weights from decisions. It does not prove causality from a recorded root cause. It does not yet provide a multi-tenant security model or semantic relevance score. Those are real boundaries, not footnotes to hide under a confident assessment.

The practical value we are testing is smaller and easier to inspect: can the team see an old forecast and result at the moment it considers a similar decision? In our example, the answer is yes. Hindsight brings the old experience forward, while SQLite preserves exact numbers and relationships. The new proposal still belongs to the decision-maker, but it has to face the evidence the organization already recorded.

For more detail, see the [Hindsight memory system on GitHub](https://github.com/vectorize-io/hindsight), the [Hindsight documentation](https://hindsight.vectorize.io/), and Vectorize's explanation of [agent memory](https://vectorize.io/what-is-agent-memory).