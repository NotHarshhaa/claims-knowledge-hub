"""Finds historical claims and judges whether they are relevant enough to use."""

from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.access import AccessScope, visible_claims
from app.core.config import Settings
from app.models import Claim
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import (
    ContextualReranker,
    LLMReranker,
    structured_scores,
    weighted_score,
)
from app.retrieval.search import (
    SearchFilter,
    count_unindexed_claims,
    keyword_search,
    semantic_search,
)
from app.schemas.analysis import Relevance, RetrievalStatus
from app.schemas.claims import ClaimAttributes, ClaimRecord
from app.services.embeddings import Embedder
from app.services.llm import LLMError
from app.services.masking import mask_sensitive


@dataclass
class Candidate:
    claim: ClaimRecord
    score: float
    breakdown: dict[str, float]


@dataclass
class Retrieval:
    candidates: list[Candidate] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def retrieve(
    session: Session,
    claim: ClaimRecord,
    attributes: ClaimAttributes,
    scope: AccessScope,
    embedder: Embedder,
    settings: Settings,
    reranker: ContextualReranker | None = None,
) -> Retrieval:
    result = Retrieval()
    search_filter = SearchFilter(scope, claim.line_of_business, claim.claim_id)
    query = mask_sensitive(
        f"{claim.title}. {claim.description} {claim.damage_description}", claim.claimant_name
    )
    limit = settings.retrieval_candidates

    keyword = keyword_search(session, query, search_filter, limit)
    try:
        query_vector = embedder.embed_query(query)
    except Exception:  # Embedding providers raise several unrelated error types.
        semantic = {}
        result.warnings.append("Semantic search was unavailable, so only keywords were used.")
    else:
        semantic = semantic_search(session, query_vector, embedder.model, search_filter, limit)
        if stale := count_unindexed_claims(session, embedder.model, search_filter):
            result.warnings.append(
                f"{stale} historical claims are not indexed for the current embedding model, so "
                "they were found by keywords only. Run scripts/seed.py --reindex."
            )

    fused = reciprocal_rank_fusion([list(semantic), list(keyword)])
    ids = list(fused)[:limit]
    rows = session.scalars(
        select(Claim)
        .where(Claim.claim_id.in_(ids), visible_claims(scope))
        .options(selectinload(Claim.sources))
    )
    for row in rows:
        record = ClaimRecord.model_validate(row)
        breakdown = structured_scores(
            attributes,
            record.attributes,
            semantic.get(record.claim_id, 0.0),
            keyword.get(record.claim_id, 0.0),
        )
        result.candidates.append(Candidate(record, weighted_score(breakdown), breakdown))

    if reranker is not None and result.candidates:
        try:
            judged = reranker.score(claim, [candidate.claim for candidate in result.candidates])
        except LLMError as error:
            result.warnings.append(f"Results were ranked without the language model. {error}")
        else:
            for candidate in result.candidates:
                if (rating := judged.get(candidate.claim.claim_id)) is not None:
                    candidate.breakdown["language_model"] = rating
                    blend = LLMReranker.BLEND
                    candidate.score = (1 - blend) * candidate.score + blend * rating

    # Equal scores keep the order that fusion gave them.
    result.candidates.sort(key=lambda item: (-item.score, ids.index(item.claim.claim_id)))
    return result


def relevance_of(score: float, settings: Settings) -> Relevance:
    if score >= settings.relevance_strong:
        return Relevance.HIGH
    if score >= settings.relevance_weak:
        return Relevance.LOW
    return Relevance.NONE


def evaluate_relevance(
    candidates: list[Candidate], settings: Settings
) -> tuple[RetrievalStatus, list[Candidate], list[Candidate]]:
    """Split candidates into those worth comparing and those set aside."""
    for status, wanted in (
        (RetrievalStatus.MATCHES_FOUND, Relevance.HIGH),
        (RetrievalStatus.WEAK_MATCHES, Relevance.LOW),
    ):
        chosen = [c for c in candidates if relevance_of(c.score, settings) is wanted]
        if chosen:
            chosen = chosen[: settings.max_matches]
            return status, chosen, [c for c in candidates if c not in chosen]
    return RetrievalStatus.NO_MATCH, [], candidates
