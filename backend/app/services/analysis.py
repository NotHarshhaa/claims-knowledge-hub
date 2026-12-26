"""Runs the workflow for a claim."""

import time

from sqlalchemy.orm import Session

from app.core.access import AccessScope
from app.core.config import get_settings
from app.graph.state import RunContext
from app.graph.workflow import build_workflow
from app.schemas.analysis import AnalysisMetrics, AnalysisResult
from app.schemas.claims import ClaimRecord
from app.services.embeddings import get_embedder
from app.services.llm import get_llm


def analyze(
    session: Session, claim: ClaimRecord, scope: AccessScope
) -> tuple[AnalysisResult, AnalysisMetrics]:
    settings = get_settings()
    context = RunContext(
        session=session,
        scope=scope,
        settings=settings,
        embedder=get_embedder(),
        llm=get_llm(),
    )
    started = time.perf_counter()
    state = build_workflow().invoke({"claim": claim}, context=context)
    elapsed = (time.perf_counter() - started) * 1000

    usage = context.usage
    cost = (
        usage.input_tokens * settings.llm_input_cost_per_million
        + usage.output_tokens * settings.llm_output_cost_per_million
    ) / 1_000_000
    metrics = AnalysisMetrics(
        provider=settings.gemini_model if context.llm else "offline rules",
        latency_ms=round(elapsed, 1),
        node_ms=context.node_ms,
        llm_calls=usage.calls,
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        estimated_cost_usd=round(cost, 6),
        statements_checked=context.statements_checked,
        statements_removed=context.statements_removed,
    )
    return state["result"], metrics


def referenced_claims(result: AnalysisResult) -> list[str]:
    """Every historical claim the result names, including those set aside."""
    named = [*result.historical_matches, *result.excluded_candidates]
    return sorted({item.claim_id for item in named})
