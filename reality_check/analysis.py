from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass


STOP_WORDS = {
    "about", "after", "again", "actual", "another", "before", "being", "business", "check", "could", "decision", "decisions", "experiment", "experiments", "feature", "from",
    "have", "into", "launch", "more", "should", "team", "that", "their", "there", "these",
    "they", "this", "through", "under", "using", "were", "what", "when", "where", "which",
    "while", "with", "would", "your", "will", "user", "users", "adoption", "forecast", "forecasts",
    "history", "historical", "lesson", "lessons", "memory", "metric", "metrics", "outcome", "outcomes",
    "past", "pilot", "previous", "proposal", "real", "result", "results", "scenario", "test", "tests", "the",
}
WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{2,}")


@dataclass
class Analysis:
    facts: list[str]
    unmatched_facts: list[str]
    retrieved_count: int
    similarities: list[str]
    contradictions: list[str]
    inferences: list[str]
    questions: list[str]
    assessment: str
    risk_level: str
    mode: str
    challenge: str


def _label(evidence: str, label: str) -> str:
    match = re.search(rf"(?im)^{re.escape(label)}\s*:\s*(.+)$", evidence)
    if match:
        return match.group(1).strip()
    match = re.search(rf"(?i){re.escape(label)}\s*:\s*([^\n.]+)", evidence)
    return match.group(1).strip() if match else ""


def _number(text: str) -> float | None:
    match = re.search(r"(-?\d+(?:\.\d+)?)\s*%?", text)
    return float(match.group(1)) if match else None


def _terms(text: str) -> set[str]:
    return {token.lower() for token in WORD.findall(text) if token.lower() not in STOP_WORDS}


def deterministic_analysis(
    *,
    title: str,
    proposal: str,
    assumptions: list[str],
    metric: str,
    expected_value: float | None,
    direction: str,
    evidence: list[str],
) -> Analysis:
    """Build an explicitly rule-based assessment from actual Hindsight recall text."""
    comparable_by_decision: dict[str, tuple[str, str, str, str, float | None, float | None, set[str], str]] = {}
    for item in evidence:
        if not item.strip():
            continue
        item = item.strip()
        prediction = _label(item, "Prediction")
        actual = _label(item, "Actual outcome")
        cause = _label(item, "Root cause")
        past_title = _label(item, "Decision")
        if not past_title:
            first = item.splitlines()[0]
            past_title = first.removeprefix("Decision:").strip() if first.lower().startswith("decision:") else "Prior decision"
        key = past_title.casefold().strip()
        existing = comparable_by_decision.get(key)
        if existing:
            old_title, old_prediction, old_actual, old_cause, old_expected, old_result, old_terms, old_text = existing
            combined_text = f"{old_text}\n{item}"
            merged_prediction = (
                prediction if "target direction:" in prediction.casefold()
                else old_prediction or prediction
            )
            merged_actual = old_actual or actual
            comparable_by_decision[key] = (
                old_title, merged_prediction, merged_actual, old_cause or cause,
                _number(merged_prediction), _number(merged_actual), old_terms | _terms(item), combined_text,
            )
        else:
            comparable_by_decision[key] = (
                past_title, prediction, actual, cause, _number(prediction), _number(actual), _terms(item), item,
            )

    all_comparable = list(comparable_by_decision.values())
    focus_terms = _terms(" ".join([title, proposal, metric, *assumptions]))
    relevant = [row for row in all_comparable if focus_terms & row[6]]
    facts = [row[7] for row in relevant]
    unmatched_facts = [row[7] for row in all_comparable if not (focus_terms & row[6])]

    # Only compare explicitly recorded assumption fields, not arbitrary words from a
    # recalled narrative. Require a meaningful phrase overlap before calling wording
    # repeated; a single common token is too weak to support that claim.
    historical_assumptions = [
        _terms(_label(item, "Assumptions"))
        for item in facts
        if _label(item, "Assumptions")
    ]
    repeated_terms: set[str] = set()
    for new_assumption in assumptions:
        new_terms = _terms(new_assumption)
        for old_terms in historical_assumptions:
            overlap = new_terms & old_terms
            if len(overlap) >= 2 and min(len(new_terms), len(old_terms)) and len(overlap) / min(len(new_terms), len(old_terms)) >= 0.5:
                repeated_terms.update(overlap)
    similarities: list[str] = []
    contradictions: list[str] = []
    inferences: list[str] = []
    questions: list[str] = []
    challenge = "No retrieved historical decision is available to challenge this proposal."
    risk = "Unrated"
    risk_rank = {"Unrated": -1, "Low": 0, "Medium": 1, "High": 2}
    numeric_comparison_found = False

    for past_title, prediction, actual, cause, expected_past, actual_past, past_terms, past_text in relevant:
        prediction_display = prediction
        if prediction and "%" not in prediction:
            expected_outcome = _label(past_text, "Expected outcome")
            if not expected_outcome:
                expected_outcome = next((
                    _label(other, "Expected outcome") for other in evidence
                    if _label(other, "Decision") == past_title and "%" in _label(other, "Expected outcome")
                ), "")
            if expected_outcome:
                prediction_display = expected_outcome
        metric_name = re.sub(r"\s*\(\s*\)\s*", " ", metric.replace("%", "")).strip()
        is_percentage = "%" in metric or "%" in prediction_display or "%" in actual
        new_target_display = f"{expected_value:g}{'%' if is_percentage else ''} {metric_name}" if expected_value is not None else "the proposed target"
        historical_metric = _label(past_text, "Actual metric") or _label(past_text, "Prediction")
        historical_metric = re.sub(r"\(?\s*target direction\s*:\s*(higher|lower)\s*\)?", " ", historical_metric, flags=re.IGNORECASE)
        historical_metric_display = re.sub(r"(?<!\w)\d+(?:\.\d+)?%?", " ", historical_metric)
        historical_metric_display = re.sub(r"\s+", " ", historical_metric_display).strip(" .,:;%")
        # Compare numeric values only when the recalled record names the same metric.
        # A generic word somewhere in a narrative is not enough to equate two metrics.
        metric_key = re.sub(r"[^a-z0-9]+", " ", metric.casefold()).strip()
        historical_metric_key = re.sub(r"[^a-z0-9]+", " ", historical_metric_display.casefold()).strip()
        historical_metric_key = re.sub(r"\b(?:at least|at most|only|of|the)\b", " ", historical_metric_key)
        historical_metric_key = " ".join(historical_metric_key.split())
        same_metric = bool(metric_key and historical_metric_key and metric_key == historical_metric_key)
        prior_direction_match = re.search(r"target direction\s*:\s*(higher|lower)", prediction, re.IGNORECASE)
        prior_direction = prior_direction_match.group(1).casefold() if prior_direction_match else ""
        current_assumption_terms = set().union(*[_terms(a) for a in assumptions]) if assumptions else set()
        prior_assumption_terms = _terms(_label(past_text, "Assumptions"))
        common = current_assumption_terms & prior_assumption_terms
        assumption_union = current_assumption_terms | prior_assumption_terms
        if len(common) >= 2 and min(len(current_assumption_terms), len(prior_assumption_terms)) and len(common) / min(len(current_assumption_terms), len(prior_assumption_terms)) >= 0.5:
            similarities.append(f"Retrieved decision “{past_title}” shares assumption language: {', '.join(sorted(common)[:6])}.")
        if prediction or actual:
            if not same_metric:
                label = historical_metric_display or "an unspecified metric"
                inferences.append(
                    f"The retrieved record uses metric “{label}”, while this proposal uses “{metric}”; "
                    "its numbers were not compared with the new target."
                )
            elif actual:
                inferences.append(
                    f"A retrieved decision recorded {prediction_display or 'an unquantified prediction'} and "
                    f"{actual}; compare that result with the new target of {new_target_display} ({direction} is favorable)."
                )
            elif prediction:
                inferences.append(
                    f"The recalled record contains a prediction ({prediction_display}) but no measured outcome; "
                    "no forecast-versus-actual comparison was made."
                )
            if same_metric and expected_past is not None and actual_past is not None and expected_past != 0:
                numeric_comparison_found = True
                miss = abs(expected_past - actual_past) / abs(expected_past)
                prior_target_missed = (
                    prior_direction == "higher" and actual_past < expected_past
                ) or (
                    prior_direction == "lower" and actual_past > expected_past
                )
                if prior_direction:
                    candidate_risk = "High" if prior_target_missed and miss >= 0.4 else "Medium" if prior_target_missed else "Low"
                    if risk_rank[candidate_risk] > risk_rank[risk]:
                        risk = candidate_risk
                if expected_past != actual_past:
                    contradictions.append(f"Historical prediction {prediction_display} differed from recorded outcome {actual} for “{past_title}”.")
                new_target_more_demanding = (
                    direction == "higher" and expected_value is not None and expected_value > actual_past
                ) or (
                    direction == "lower" and expected_value is not None and expected_value < actual_past
                )
                if new_target_more_demanding and prior_target_missed:
                    contradictions.append(
                        f"The new favorable target ({new_target_display}) is more demanding than the retrieved actual "
                        f"({actual or actual_past}), while the previous target was missed."
                    )
        if cause and same_metric:
            inferences.append(f"The stored outcome record lists this explanation for its result: {cause} (not independently verified).")
        if same_metric and expected_value is not None and expected_past is not None and actual_past is not None:
            lesson = _label(past_text, "Lesson")
            challenge = (
                f"Your history records a forecast of {prediction_display or expected_past} and a measured result of "
                f"{actual or actual_past} for “{past_title}”. The recorded cause was {cause or 'not recorded'}. "
                f"The recorded lesson was {lesson or 'not recorded'}. "
                f"What evidence shows that this cause has been addressed before relying on a new target of "
                f"{new_target_display}?"
            )

    if relevant and expected_value is not None and not numeric_comparison_found:
        challenge = (
            "Hindsight returned related context, but no recalled forecast/outcome pair clearly names the proposed metric. "
            "Treat it as context rather than a numeric comparison. What evidence supports the new target?"
        )

    if repeated_terms:
        inferences.append(
            "Potentially repeated assumption wording (lexical overlap in recorded assumption fields): "
            + ", ".join(sorted(repeated_terms)[:8]) + "."
        )
    if not evidence:
        inferences.append("Hindsight returned no historical evidence for this request; this assessment cannot compare past outcomes.")
        questions.append("What baseline or prior experiment supports the expected result?")
        questions.append("How will the team verify that the key assumptions hold before committing?")
    elif not relevant:
        challenge = (
            f"Hindsight returned {len(all_comparable)} memory record(s), but none shared a specific topic with this proposal. "
            "No historical comparison was made. What baseline or prior experiment supports the target?"
        )
        inferences.append("The returned memories did not pass the explicit topic-overlap check, so they were excluded from the assessment.")
        questions.append("What baseline or prior experiment supports the expected result?")
        questions.append("Which specific past decision should be compared with this proposal?")
    else:
        questions.append("What evidence demonstrates that the recorded failure explanation has been addressed?")
        questions.append(f"What early indicator and review date will trigger a course correction if {metric} misses the target?")
    if expected_value is not None and direction not in {"higher", "lower"}:
        questions.append("Is the expected metric value a target, a forecast, or a minimum threshold?")

    assessment = (
        "A comparable historical target was materially missed. Validate the recorded failure explanation and set an early checkpoint before scaling."
        if risk == "High" else
        "Use the retrieved history to validate the assumptions and define a measurable checkpoint before committing further resources."
        if risk == "Medium" else
        "There is not enough recalled history to judge this proposal against past results. Set a baseline and plan a short validation."
        if not relevant else
        "Hindsight returned context, but no directly comparable forecast/outcome pair was established. Treat the risk as unrated and define a baseline before acting."
    )
    return Analysis(
        facts=facts,
        unmatched_facts=unmatched_facts,
        retrieved_count=len(evidence),
        similarities=similarities,
        contradictions=contradictions,
        inferences=inferences,
        questions=questions,
        assessment=assessment,
        risk_level="Insufficient evidence" if not evidence else risk,
        mode="Deterministic evidence-based analysis",
        challenge=challenge,
    )


def groq_assessment(
    *,
    api_key: str,
    model: str,
    title: str,
    proposal: str,
    assumptions: list[str],
    evidence: list[str],
    timeout: float = 25,
) -> str:
    """Call Groq's documented OpenAI-compatible Chat Completions endpoint."""
    prompt = {
        "proposal": {"title": title, "description": proposal, "assumptions": assumptions},
        "retrieved_hindsight_evidence": evidence,
        "rules": [
            "Only make historical claims explicitly supported by retrieved_hindsight_evidence.",
            "Separate evidence from inference and recommendation.",
            "If the evidence is empty or insufficient, say so plainly.",
            "Challenge assumptions; do not simply agree with the proposal.",
        ],
    }
    body = json.dumps({
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": "You are Reality Check, a cautious decision analyst grounded only in supplied organizational memory."},
            {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
        ],
    }).encode("utf-8")
    request = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        text = payload["choices"][0]["message"]["content"].strip()
        if not text:
            raise ValueError("Groq returned an empty assessment")
        return text
    except urllib.error.HTTPError as exc:
        # Do not expose response bodies: providers may echo submitted data or credentials.
        raise RuntimeError(f"Groq request failed with HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Groq request failed ({type(exc).__name__})") from None


def analyze_proposal(**kwargs) -> Analysis:
    api_key = kwargs.pop("api_key", "")
    model = kwargs.pop("model", "openai/gpt-oss-120b")
    result = deterministic_analysis(**kwargs)
    if not api_key:
        return result
    try:
        result.assessment = groq_assessment(
            api_key=api_key,
            model=model,
            title=kwargs["title"],
            proposal=kwargs["proposal"],
            assumptions=kwargs["assumptions"],
            evidence=kwargs["evidence"],
        )
        result.mode = f"Groq-assisted ({model}); facts remain the exact Hindsight recall results"
    except RuntimeError:
        result.mode = "Deterministic evidence-based analysis (Groq request failed)"
    return result
