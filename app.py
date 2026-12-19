from __future__ import annotations

import uuid
from datetime import date

import pandas as pd
import streamlit as st

from reality_check.config import (
    APP_HOST,
    APP_PORT,
    DATABASE_PATH,
    GROQ_API_KEY,
    GROQ_MODEL,
    HINDSIGHT_BANK_ID,
    HINDSIGHT_URL,
    RECALL_BUDGET,
)
from reality_check.database import Database
from reality_check.memory import MemoryService
from reality_check.services import DecisionService, ValidationError, seed_demo


st.set_page_config(
    page_title="Reality Check | Decision Intelligence",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { --rc-bg: #0d1118; --rc-panel: #151c26; --rc-line: #293342; --rc-text: #eef3f8; --rc-muted: #98a7b8; --rc-accent: #54d6b2; }
    .stApp { background: var(--rc-bg); }
    .block-container { padding-top: 1.8rem; max-width: 1440px; }
    [data-testid="stSidebar"] { background: #101720; border-right: 1px solid var(--rc-line); }
    .rc-eyebrow { color: var(--rc-accent); text-transform: uppercase; letter-spacing: .15em; font-size: .72rem; font-weight: 700; }
    .rc-title { font-size: 2.15rem; line-height: 1.12; font-weight: 740; letter-spacing: -.04em; margin: .2rem 0 .45rem 0; }
    .rc-subtitle { color: var(--rc-muted); font-size: 1rem; margin-bottom: 1.4rem; }
    .rc-panel { background: var(--rc-panel); border: 1px solid var(--rc-line); border-radius: 12px; padding: 1rem 1.15rem; }
    .rc-small { color: var(--rc-muted); font-size: .82rem; }
    div[data-testid="stMetric"] { background: var(--rc-panel); border: 1px solid var(--rc-line); border-radius: 10px; padding: 1rem; }
    div[data-testid="stMetricValue"] { color: var(--rc-text); }
    .stButton > button[kind="primary"] { background: var(--rc-accent); color: #09211b; border: 0; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_database() -> Database:
    return Database(DATABASE_PATH)


@st.cache_resource
def get_memory() -> MemoryService:
    return MemoryService(get_database(), HINDSIGHT_URL, HINDSIGHT_BANK_ID, recall_budget=RECALL_BUDGET)


@st.cache_data(ttl=10, show_spinner=False)
def check_hindsight_bank() -> tuple[bool, str]:
    try:
        get_memory().ensure_bank()
        return True, "connected"
    except Exception as exc:
        return False, type(exc).__name__


def get_service() -> DecisionService:
    return DecisionService(get_database(), get_memory(), GROQ_API_KEY, GROQ_MODEL)


db = get_database()
memory = get_memory()
service = get_service()
memory_ready, memory_error = check_hindsight_bank()


def page_header(eyebrow: str, title: str, subtitle: str) -> None:
    st.markdown(f'<div class="rc-eyebrow">{eyebrow}</div><div class="rc-title">{title}</div><div class="rc-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def split_assumptions(raw: str) -> list[str]:
    return [line.strip(" -\t") for line in raw.splitlines() if line.strip(" -\t")]


def render_analysis(analysis, evidence: list[str]) -> None:
    if analysis is None:
        st.warning("Historical memory was not checked successfully. No memory-informed recommendation was generated.")
        return
    st.caption(f"Analysis mode: {analysis.mode}. Retrieved records are screened for explicit topic overlap before they support comparisons.")
    if analysis.retrieved_count and not analysis.facts:
        st.info(f"Hindsight returned {analysis.retrieved_count} record(s), but none passed the topic-overlap screen. No historical comparison was made.")
    if analysis.facts:
        st.subheader("Stored history returned by Hindsight")
        st.caption("These are records from the memory bank; they have not been independently audited.")
        for i, fact in enumerate(analysis.facts, 1):
            with st.expander(f"Memory {i}", expanded=(i == 1)):
                st.write(fact)
    elif not analysis.retrieved_count:
        st.info("Hindsight returned no memories for this query. The assessment does not claim prior evidence.")
    if analysis.unmatched_facts:
        with st.expander(f"Other Hindsight results not used in assessment ({len(analysis.unmatched_facts)})"):
            st.caption("Returned by Hindsight but excluded because the proposal had no explicit topic overlap with these records.")
            for fact in analysis.unmatched_facts:
                st.write(fact)
    st.subheader("Reality check")
    risk_color = "🔴" if analysis.risk_level == "High" else "🟠" if analysis.risk_level == "Medium" else "⚪"
    st.markdown(f"**Risk signal: {risk_color} {analysis.risk_level}**")
    st.write(analysis.assessment)
    if analysis.challenge:
        st.warning(analysis.challenge)
    left, right = st.columns(2)
    with left:
        st.markdown("**Similarities to previous decisions**")
        if analysis.similarities:
            for item in analysis.similarities:
                st.text(f"• {item}")
        else:
            st.caption("No meaningful overlap was found in explicitly recorded assumption wording. Topic records remain available above.")
        st.markdown("**Potentially repeated assumption wording**")
        repeated = [item for item in analysis.inferences if item.startswith("Potentially repeated assumption")]
        if repeated:
            for item in repeated:
                st.text(f"• {item}")
        else:
            st.caption("No repeated assumption language was identified in retrieved memories.")
    with right:
        st.markdown("**Contradictions and forecast gaps**")
        if analysis.contradictions:
            for item in analysis.contradictions:
                st.text(f"• {item}")
        else:
            st.caption("No numeric contradiction was identified in the retrieved evidence.")
        st.markdown("**Inferences from the retrieved facts**")
        if analysis.inferences:
            for item in analysis.inferences:
                if not item.startswith("Potentially repeated assumption"):
                    st.text(f"• {item}")
        else:
            st.caption("No additional inference was formed.")
    st.markdown("**Questions to resolve**")
    for item in analysis.questions:
        st.text(f"• {item}")


def retry_memory_events() -> None:
    pending = db.pending_memory_events()
    if not pending:
        st.info("All recorded memory events are synced.")
        return
    with st.spinner(f"Retrying {len(pending)} Hindsight event(s)…"):
        synced, failed = memory.sync_pending()
    if failed:
        st.warning(f"Synced {synced}; {failed} remain pending. Hindsight was not marked successful for those events.")
    else:
        st.success(f"Synced {synced} event(s) to Hindsight.")
    st.rerun()


with st.sidebar:
    st.markdown('<div class="rc-eyebrow">DECISION INTELLIGENCE</div><div style="font-size:1.55rem;font-weight:760;margin:.2rem 0 1rem">◈ Reality Check</div>', unsafe_allow_html=True)
    nav = st.radio(
        "Workspace",
        ["Dashboard", "Record decision", "Reality check", "Decision history", "Record outcome"],
        label_visibility="collapsed",
    )
    st.divider()
    if memory_ready:
        st.success(f"Hindsight connected · {HINDSIGHT_BANK_ID}")
    else:
        st.error(f"Hindsight unavailable · {memory_error}")
        st.caption("Memory-backed analysis is disabled until the local Hindsight API is reachable.")
    if GROQ_API_KEY:
        st.caption(f"Reasoning: Groq configured · {GROQ_MODEL}")
    else:
        st.caption("Reasoning: deterministic evidence analysis")
    st.caption("Local ledger · E: project storage")


if nav == "Dashboard":
    page_header("DECISION INTELLIGENCE", "Your history, in view.", "Capture what the team expected. Compare it with what actually happened. Put the evidence to work on the next call.")
    stats = db.dashboard()
    cols = st.columns(4)
    cols[0].metric("Decisions", stats["total"])
    cols[1].metric("Met target", stats["successes"], help="Counted only when the forecast and outcome use the same named metric and direction.")
    cols[2].metric("Awaiting", stats["awaiting"])
    cols[3].metric("Missed target", stats["failures"], help="Counted only when the forecast and outcome use the same named metric and direction.")
    if stats["not_comparable"]:
        st.caption(f"{stats['with_outcome']} outcomes recorded · {stats['not_comparable']} use a different metric label and are excluded from target comparisons.")
    if st.button("Initialize demo story", type="primary", help="Adds sample rows once and retains the decision/outcome stories in the configured Hindsight bank."):
        with st.spinner("Preparing synthetic demo decisions and retaining their history…"):
            try:
                result = seed_demo(db, memory)
                if result["errors"] or result["pending"]:
                    st.warning(f"Demo rows prepared. {result['memory_events_synced']} memory events synced; {result['pending']} pending. {', '.join(result['errors'])}")
                else:
                    if result["decisions_created"]:
                        st.success(f"Demo ready: added {result['decisions_created']} new decision(s) and synced {result['memory_events_synced']} real Hindsight memory event(s).")
                    else:
                        st.success("Demo is already initialized. No duplicate records were added; the Hindsight memories remain available.")
                st.rerun()
            except Exception as exc:
                st.error(f"Demo setup failed ({type(exc).__name__}). Check the local Hindsight status and retry.")
    with st.expander("Reset synthetic demo rows"):
        st.caption("This removes only synthetic demo rows from the local SQLite ledger. Hindsight is deliberately left intact; its persistent synthetic memories may still appear in future recalls.")
        reset_confirmed = st.checkbox("I understand Hindsight memories will remain", key="demo_reset_confirmed")
        if st.button("Clear synthetic rows from SQLite", disabled=not reset_confirmed, key="reset_demo_rows"):
            count = db.reset_demo_records()
            st.success(f"Removed {count} synthetic decision record(s) from the local SQLite ledger. Hindsight storage was not changed.")
            st.rerun()
    pending_count = len(db.pending_memory_events())
    if pending_count:
        st.warning(f"{pending_count} memory event(s) still need Hindsight sync. Exact records remain in SQLite.")
        if st.button("Retry pending memory sync", key="dashboard_retry"):
            retry_memory_events()
    st.markdown("### Forecasts versus outcomes")
    chart_rows = [
        {"Decision": row["title"], "Expected": row["expected_value"], "Actual": row["actual_value"], "Metric": row["expected_metric"]}
        for row in db.list_decisions()
        if row["actual_value"] is not None
        and row["expected_metric"].strip().casefold() == row["actual_metric"].strip().casefold()
    ]
    if chart_rows:
        frame = pd.DataFrame(chart_rows).set_index("Decision")[["Expected", "Actual"]]
        st.bar_chart(frame, height=280, stack=False, alt="Side-by-side expected and actual values for decisions with matching metric names")
    else:
        st.info("Once an outcome uses the same metric as its original forecast, the comparison will appear here.")
    recent, lessons = st.columns([1.2, 1])
    with recent:
        st.markdown("### Recent activity")
        if stats["recent_activity"]:
            rows = [{"When (UTC)": item["timestamp"], "Activity": item["event"], "Decision": item["decision"], "Category": item["category"]} for item in stats["recent_activity"]]
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.caption("No decisions yet. Initialize the demo story or record a decision.")
    with lessons:
        st.markdown("### Lessons carried forward")
        if stats["lessons"]:
            for lesson in stats["lessons"]:
                st.markdown(f"**{lesson['title']}**")
                st.write(lesson["lessons_learned"])
        else:
            st.caption("Lessons will appear here when outcomes are recorded.")

elif nav == "Record decision":
    page_header("CAPTURE A DECISION", "Make the bet explicit.", "Record the reasoning, assumptions, and measurable expectation before the outcome is known.")
    with st.form("record_decision_form", clear_on_submit=True):
        title = st.text_input("Decision title *", placeholder="Launch a guided onboarding checklist")
        description = st.text_area("What are you deciding? *", placeholder="Describe the product, team, or business change.", height=90)
        c1, c2 = st.columns(2)
        category = c1.selectbox("Category *", ["Product", "Growth", "Customer Experience", "Monetization", "Operations", "People", "Other"])
        decision_date = c2.date_input("Decision date", value=date.today())
        reasoning = st.text_area("Why does this make sense now? *", height=90)
        assumptions_raw = st.text_area("Key assumptions * (one per line)", placeholder="Users will notice the new feature\nThe new flow removes a real friction point", height=90)
        expected_outcome = st.text_area("Expected outcome *", placeholder="What result do you expect and over what period?", height=70)
        c3, c4, c5 = st.columns([1.1, 1, 1])
        expected_metric = c3.text_input("Metric *", placeholder="Feature adoption")
        expected_value = c4.number_input("Expected value *", value=25.0, step=1.0)
        direction_label = c5.selectbox("Favorable when", ["Higher", "Lower"])
        submitted = st.form_submit_button("Save decision and check history", type="primary", width="stretch")
    if submitted:
        payload = {
            "submission_key": st.session_state.setdefault("decision_submission_key", str(uuid.uuid4())),
            "title": title, "description": description, "category": category,
            "decision_date": decision_date.isoformat(), "reasoning": reasoning,
            "assumptions": split_assumptions(assumptions_raw), "expected_outcome": expected_outcome,
            "expected_metric": expected_metric, "expected_value": float(expected_value),
            "expected_direction": direction_label.casefold(),
        }
        try:
            with st.spinner("Saving the decision, checking Hindsight, and retaining the decision event…"):
                result = service.submit_decision(payload)
            st.session_state["decision_submission_key"] = str(uuid.uuid4())
            if not result.created:
                st.info("This submission was already recorded. No duplicate decision or memory event was created.")
            else:
                if result.retain_error:
                    st.warning(f"Saved to SQLite, but Hindsight retain failed ({result.retain_error}). The decision is not marked synced; retry it from the dashboard.")
                if result.recall_error:
                    st.error(f"Historical recall failed ({result.recall_error}); no memory-informed analysis is claimed.")
                if not result.retain_error and not result.recall_error:
                    st.success("Decision saved and retained in Hindsight. Historical recall completed.")
            if result.analysis:
                render_analysis(result.analysis, result.evidence)
        except ValidationError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Decision could not be saved ({type(exc).__name__}). Review the required fields and local database status.")

elif nav == "Reality check":
    page_header("CHALLENGE THE PROPOSAL", "Ask what history says.", "A new proposal is checked against actual Hindsight recall. If memory is unavailable, the analysis stops and says so.")
    with st.form("analysis_form"):
        title = st.text_input("Proposal title *", placeholder="Launch another feature")
        proposal = st.text_area("Proposal *", placeholder="What is the team proposing, and for whom?", height=100)
        assumptions_raw = st.text_area("Assumptions to challenge * (one per line)", placeholder="Users will discover the feature during onboarding", height=80)
        c1, c2, c3 = st.columns([1.2, 1, 1])
        metric = c1.text_input("Expected metric *", placeholder="Feature adoption")
        value = c2.number_input("Expected value *", value=25.0, step=1.0)
        direction = c3.selectbox("Favorable when", ["Higher", "Lower"], key="analysis_direction")
        run_analysis = st.form_submit_button("Retrieve history and challenge", type="primary")
    if run_analysis:
        try:
            with st.spinner("Recalling relevant decisions from Hindsight…"):
                analysis, evidence, error = service.analyze(
                    title=title, proposal=proposal, assumptions=split_assumptions(assumptions_raw),
                    metric=metric, expected_value=float(value), direction=direction.casefold(),
                )
            if error:
                st.error(f"Hindsight recall failed ({error}). Historical memory was not checked; no recommendation was generated.")
            else:
                render_analysis(analysis, evidence)
        except ValidationError as exc:
            st.error(str(exc))

elif nav == "Decision history":
    page_header("ORGANIZATIONAL MEMORY", "Decisions, not anecdotes.", "Search the exact ledger and inspect the expected result beside the recorded outcome and lesson.")
    c1, c2, c3 = st.columns([2, 1, 1])
    search = c1.text_input("Search decisions", placeholder="Try onboarding, retention, pricing…")
    categories = ["All"] + sorted({d["category"] for d in db.list_decisions()})
    category_filter = c2.selectbox("Category", categories)
    status_labels = {"All": "All", "Awaiting outcome": "monitoring", "Outcome recorded": "outcome_recorded"}
    status_label = c3.selectbox("Status", list(status_labels))
    decisions = db.list_decisions(search=search, category=category_filter, status=status_labels[status_label])
    if decisions:
        summary = [{"Decision": d["title"], "Category": d["category"], "Date": d["decision_date"], "Expected": f"{d['expected_value']:g} {d['expected_metric']}", "Actual": f"{d['actual_value']:g} {d['actual_metric']}" if d["actual_value"] is not None else "Awaiting outcome", "Memory": d["memory_sync_status"].title()} for d in decisions]
        st.dataframe(pd.DataFrame(summary), width="stretch", hide_index=True)
        selected = st.selectbox("Open a decision", decisions, format_func=lambda d: f"{d['title']} · {d['decision_date']}", key="history_selected")
        st.markdown(f"### {selected['title']}")
        st.caption(f"{selected['category']} · {selected['decision_date']} · {selected['status'].replace('_', ' ').title()} · Hindsight {selected['memory_sync_status']}")
        st.write(selected["description"])
        a, b = st.columns(2)
        with a:
            st.markdown("**Reasoning**")
            st.write(selected["reasoning"])
            st.markdown("**Assumptions**")
            for assumption in selected["assumptions"]:
                st.markdown(f"- {assumption}")
        with b:
            st.markdown("**Expected outcome**")
            st.write(selected["expected_outcome"])
            st.metric(f"Expected {selected['expected_metric']}", f"{selected['expected_value']:g}")
        if selected["actual_value"] is not None:
            st.divider()
            st.markdown("**Actual outcome**")
            st.write(selected["actual_outcome"])
            st.metric(f"Actual {selected['actual_metric']}", f"{selected['actual_value']:g}")
            st.markdown("**Root cause**")
            st.write(selected["root_cause"])
            st.markdown("**Lesson**")
            st.write(selected["lessons_learned"])
        if selected["memory_sync_status"] != "synced" and st.button("Retry pending Hindsight events", key="history_retry"):
            retry_memory_events()
    else:
        st.info("No decisions match these filters.")

elif nav == "Record outcome":
    page_header("CLOSE THE LOOP", "What actually happened?", "Capture the result and lesson as a new event. The original prediction remains unchanged.")
    awaiting = [d for d in db.list_decisions() if d["actual_value"] is None]
    if not awaiting:
        st.info("Every recorded decision already has an outcome. Add a decision first or use the demo story.")
    else:
        with st.form("record_outcome_form", clear_on_submit=True):
            decision = st.selectbox("Decision", awaiting, format_func=lambda d: f"{d['title']} · expected {d['expected_value']:g} {d['expected_metric']}")
            actual_outcome = st.text_area("What happened? *", placeholder="Describe the observed result and measurement window.", height=80)
            c1, c2 = st.columns(2)
            actual_metric = c1.text_input("Actual metric *", value=decision["expected_metric"])
            actual_value = c2.number_input("Actual value *", value=0.0, step=1.0)
            root_cause = st.text_area("Why did the result differ or match? *", height=70)
            lessons = st.text_area("Lesson learned *", height=70)
            save_outcome = st.form_submit_button("Record outcome and retain lesson", type="primary")
        if save_outcome:
            try:
                with st.spinner("Saving the outcome and retaining its lesson in Hindsight…"):
                    outcome, created, error = service.record_outcome({
                        "decision_id": decision["id"], "actual_outcome": actual_outcome,
                        "actual_metric": actual_metric, "actual_value": float(actual_value),
                        "root_cause": root_cause, "lessons_learned": lessons,
                    })
                if not created:
                    st.info("An outcome already exists for this decision; no duplicate was created.")
                elif error:
                    st.warning(f"Outcome saved to SQLite, but Hindsight retain failed ({error}). It remains unsynced and can be retried.")
                else:
                    st.success("Outcome saved and its lesson retained in Hindsight for future recall.")
            except ValidationError as exc:
                st.error(str(exc))

