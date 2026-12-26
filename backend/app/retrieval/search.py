"""Semantic and keyword search over the historical passages a user may see."""

from dataclasses import dataclass

from sqlalchemy import Select, func, select, text
from sqlalchemy.orm import Session

from app.core.access import AccessScope, visible_claims
from app.models import Claim, ClaimChunk
from app.retrieval.bm25 import BM25Index
from app.schemas.claims import LineOfBusiness


@dataclass(frozen=True)
class SearchFilter:
    """Limits a search to resolved claims in one line of business that the user may see."""

    scope: AccessScope
    line_of_business: LineOfBusiness
    exclude_claim_id: str

    def apply(self, statement: Select) -> Select:
        return statement.join(Claim, Claim.claim_id == ClaimChunk.claim_id).where(
            visible_claims(self.scope),
            Claim.kind == "historical",
            Claim.line_of_business == self.line_of_business,
            Claim.claim_id != self.exclude_claim_id,
        )


def _best_per_claim(scored: list[tuple[str, float]], limit: int) -> dict[str, float]:
    best: dict[str, float] = {}
    for claim_id, score in scored:
        best[claim_id] = max(score, best.get(claim_id, 0.0))
    ranked = sorted(best.items(), key=lambda pair: (-pair[1], pair[0]))
    return dict(ranked[:limit])


def semantic_search(
    session: Session, query: list[float], model: str, search_filter: SearchFilter, limit: int
) -> dict[str, float]:
    """Cosine similarity of the best passage in each claim, best claim first."""
    if session.get_bind().dialect.name == "postgresql":
        # Keep scanning the index until enough rows pass the access filter.
        session.execute(text("SET LOCAL hnsw.iterative_scan = strict_order"))
        distance = ClaimChunk.embedding.cosine_distance(query)
        statement = search_filter.apply(select(ClaimChunk.claim_id, distance)).where(
            ClaimChunk.embedding_model == model
        )
        # A claim has several passages, so fetch extra rows before grouping by claim.
        rows = session.execute(statement.order_by(distance).limit(limit * 5)).all()
        scored = [(claim_id, 1 - gap) for claim_id, gap in rows]
    else:
        statement = search_filter.apply(select(ClaimChunk.claim_id, ClaimChunk.embedding)).where(
            ClaimChunk.embedding_model == model
        )
        # Stored vectors and the query are unit length, so the dot product is the cosine.
        scored = [
            (claim_id, sum(a * b for a, b in zip(query, vector, strict=True)))
            for claim_id, vector in session.execute(statement).all()
        ]
    return _best_per_claim(scored, limit)


def keyword_search(
    session: Session, query: str, search_filter: SearchFilter, limit: int
) -> dict[str, float]:
    """BM25 score of the best passage in each claim, best claim first.

    The index is built in memory from the passages the user may see. That keeps hidden
    claims from influencing term statistics, and suits thousands of claims, not millions.
    """
    rows = session.execute(
        search_filter.apply(select(ClaimChunk.claim_id, ClaimChunk.content))
    ).all()
    scores = BM25Index([content for _, content in rows]).scores(query)
    scored = [
        (claim_id, score) for (claim_id, _), score in zip(rows, scores, strict=True) if score > 0
    ]
    return _best_per_claim(scored, limit)


def count_unindexed_claims(session: Session, model: str, search_filter: SearchFilter) -> int:
    """How many searchable claims have no passages for the current embedding model."""
    total = search_filter.apply(select(func.count(ClaimChunk.claim_id.distinct())))
    indexed = total.where(ClaimChunk.embedding_model == model)
    return session.scalar(total) - session.scalar(indexed)
