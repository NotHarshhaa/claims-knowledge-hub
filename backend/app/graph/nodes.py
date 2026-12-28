"""Workflow steps. Each reads the state and returns only the keys it changes."""

import time
from collections.abc import Callable
from datetime import date
from functools import wraps

from langgraph.runtime import Runtime

from app.agents.claim_analyzer import analyze_claim
from app.agents.comparison_agent import add_llm_findings, compare_claims
from app.agents.evidence_validator import (
    find_contradictions,
    find_gaps_in_history,
    find_gaps_in_new_claim,
    validate_match,
)
from app.agents.investigation_planner import (
    add_considerations,
    add_llm_steps,
    plan_investigation,
)
from app.agents.retrieval_agent import evaluate_relevance, relevance_of, retrieve
from app.agents.wording import join
from app.core.observability import tracer
from app.graph.state import AnalysisState, RunContext
from app.retrieval.reranker import LLMReranker
from app.schemas.analysis import AnalysisResult, ExcludedCandidate, Relevance, RetrievalStatus
from app.services.llm import LLMError
from app.services.untrusted import warn_about

Node = Callable[[AnalysisState, Runtime[RunContext]], dict]


def timed(node: Node) -> Node:
    @wraps(node)
    def wrapper(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
        started = time.perf_counter()
        with tracer.start_as_current_span(f"workflow.{node.__name__}"):
            update = node(state, runtime)
        elapsed = (time.perf_counter() - started) * 1000
        runtime.context.node_ms[node.__name__] = round(elapsed, 1)
        return update

    return wrapper


@timed
def claim_intake(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    """Flag basic problems with the claim before any analysis."""
    claim = state["claim"]
    warnings = []
    if claim.reported_date < claim.incident_date:
        warnings.append("The claim was reported before the recorded date of loss.")
    if claim.incident_date > date.today():
        warnings.append("The recorded date of loss is in the future.")
    if not claim.sources:
        warnings.append("No supporting documents are attached to this claim.")
    if runtime.context.llm is not None:
        warnings += warn_about(claim)
    return {"warnings": warnings}


@timed
def claim_analyzer(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    context = runtime.context
    analysis = analyze_claim(state["claim"], context.llm, context.usage)
    return {
        "attributes": analysis.attributes,
        "attribute_origins": analysis.origins,
        "warnings": analysis.warnings,
    }


@timed
def retrieval_engine(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    context = runtime.context
    reranker = None
    if context.settings.reranker == "llm" and context.llm is not None:
        reranker = LLMReranker(context.llm, context.usage)
    found = retrieve(
        context.session,
        state["claim"],
        state["attributes"],
        context.scope,
        context.embedder,
        context.settings,
        reranker,
    )
    return {"candidates": found.candidates, "warnings": found.warnings}


@timed
def relevance_evaluator(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    status, selected, set_aside = evaluate_relevance(state["candidates"], runtime.context.settings)
    return {"status": status, "selected": selected, "set_aside": set_aside}


def _compare_selected(state: AnalysisState, context: RunContext) -> list:
    return [
        compare_claims(
            state["claim"],
            state["attributes"],
            candidate,
            relevance_of(candidate.score, context.settings),
        )
        for candidate in state["selected"]
    ]


@timed
def comparison_engine(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    context = runtime.context
    matches = _compare_selected(state, context)
    warnings = []
    if context.llm is not None:
        for match, candidate in zip(matches, state["selected"], strict=True):
            warnings += warn_about(candidate.claim)
            try:
                add_llm_findings(state["claim"], candidate.claim, match, context.llm, context.usage)
            except LLMError as error:
                warnings.append(f"{match.claim_id} was compared with rules only. {error}")
    return {"matches": matches, "warnings": warnings}


@timed
def uncertainty_analysis(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    """Show weak matches for context, and say plainly that they are weak."""
    return {
        "matches": _compare_selected(state, runtime.context),
        "uncertainties": [
            "The historical claims found are only loosely related. Treat them as background, "
            "not as precedents."
        ],
        "review_reasons": ["Only weak historical matches were found."],
    }


@timed
def no_match_response(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    return {
        "matches": [],
        "uncertainties": [
            "No sufficiently comparable historical claims were found among those you can access. "
            "This claim needs to be investigated on its own facts."
        ],
        "review_reasons": ["No comparable historical claims were found."],
    }


@timed
def evidence_validator(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    context, claim = runtime.context, state["claim"]
    history = {candidate.claim.claim_id: candidate.claim for candidate in state["selected"]}

    matches = []
    for match in state["matches"]:
        match, checked, removed = validate_match(match, claim, history[match.claim_id])
        context.statements_checked += checked
        context.statements_removed += removed
        matches.append(match)

    contradictions = find_contradictions(claim, state["attributes"])
    gaps = find_gaps_in_new_claim(claim, state["attributes"])
    for past in history.values():
        contradictions += find_contradictions(past, past.attributes)
        gaps += find_gaps_in_history(past)
    return {"matches": matches, "contradictions": contradictions, "gaps": gaps}


@timed
def human_review(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    """Pass conflicts to the adjuster. Nothing here picks a side."""
    return {"review_reasons": [conflict.description for conflict in state["contradictions"]]}


@timed
def investigation_planner(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    context, claim = runtime.context, state["claim"]
    # Lessons only come from strong matches. Weak ones are shown but not learned from.
    strong = [
        candidate.claim
        for candidate in state["selected"]
        if state["status"] is RetrievalStatus.MATCHES_FOUND
    ]
    plan = plan_investigation(
        state["attributes"],
        strong,
        [item for item in state["contradictions"] if item.claim_id == claim.claim_id],
        [item for item in state["gaps"] if item.claim_id == claim.claim_id],
    )
    warnings = []
    if context.llm is not None:
        try:
            extra, checked, removed = add_llm_steps(claim, strong, plan, context.llm, context.usage)
        except LLMError as error:
            warnings.append(f"Suggested steps come from rules only. {error}")
        else:
            plan += extra
            context.statements_checked += checked
            context.statements_removed += removed
    matches = state["matches"]
    add_considerations(matches, plan)
    return {"recommendations": plan, "matches": matches, "warnings": warnings}


def _summarize(state: AnalysisState) -> str:
    matches = state["matches"]
    if state["status"] is RetrievalStatus.NO_MATCH:
        return "No sufficiently comparable historical claims were found."
    if state["status"] is RetrievalStatus.WEAK_MATCHES:
        noun = "claim is" if len(matches) == 1 else "claims are"
        return f"{len(matches)} historical {noun} loosely related. None is a close match."
    near = [match.claim_id for match in matches if match.comparability == "near_match"]
    comparable = [match.claim_id for match in matches if match.comparability == "comparable"]
    parts = []
    if comparable:
        noun = "is a comparable claim" if len(comparable) == 1 else "are comparable claims"
        parts.append(f"{join(comparable)} {noun}.")
    if near:
        verb = "looks" if len(near) == 1 else "look"
        parts.append(
            f"{join(near)} {verb} similar but differ{'s' if len(near) == 1 else ''} in coverage "
            "or liability, so the outcome does not carry over."
        )
    conflicted = sorted({item.claim_id for item in state["contradictions"]})
    if conflicted:
        verb = "contains" if len(conflicted) == 1 else "contain"
        parts.append(f"The evidence for {join(conflicted)} {verb} conflicts.")
    return " ".join(parts)


@timed
def response_generator(state: AnalysisState, runtime: Runtime[RunContext]) -> dict:
    claim, attributes, matches = state["claim"], state["attributes"], state["matches"]
    settings = runtime.context.settings

    uncertainties = list(state.get("uncertainties", []))
    if attributes.liability_context in ("unknown", "under_investigation"):
        uncertainties.append("Liability has not been settled and needs further investigation.")
    uncertainties += [
        gap.description
        for gap in state["gaps"]
        if gap.claim_id != claim.claim_id or gap.item in attributes.__class__.model_fields
    ]

    review_reasons = [
        *state.get("review_reasons", []),
        *(
            item.text if match.claim_id in item.text else f"{match.claim_id}: {item.text}"
            for match in matches
            for item in match.differences
            if item.material
        ),
    ]
    excluded = [
        ExcludedCandidate(
            claim_id=candidate.claim.claim_id,
            title=candidate.claim.title,
            relevance_score=round(candidate.score, 3),
            reason="Over the limit on matches shown"
            if relevance_of(candidate.score, settings) is Relevance.HIGH
            else "Not similar enough",
        )
        for candidate in state["set_aside"]
    ]
    return {
        "result": AnalysisResult(
            claim_id=claim.claim_id,
            retrieval_status=state["status"],
            summary=_summarize(state),
            attributes=attributes,
            attribute_origins=state["attribute_origins"],
            historical_matches=matches,
            excluded_candidates=excluded,
            contradictions=state["contradictions"],
            information_gaps=state["gaps"],
            recommendations=state["recommendations"],
            uncertainties=uncertainties,
            warnings=state.get("warnings", []),
            review_reasons=review_reasons,
        )
    }
