import pytest
from sqlalchemy import select

from app.agents.retrieval_agent import retrieve
from app.core.access import AccessScope
from app.core.config import get_settings
from app.evaluation.metrics import ndcg_at_k, precision_at_k, recall_at_k, reciprocal_rank
from app.models import Claim, ClaimChunk
from app.retrieval.bm25 import BM25Index
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.reranker import severity_similarity, similarity
from app.schemas.auth import Role
from app.schemas.claims import DamageCategory, IncidentContext, Severity
from app.services.claims import index_claims
from app.services.embeddings import HashingEmbedder, get_embedder


def scope(role: str = "adjuster", *regions: str) -> AccessScope:
    return AccessScope("test", Role(role), frozenset(regions or ("west", "central")))


def search(session, claim, access, embedder=None):
    return retrieve(
        session, claim, claim.attributes, access, embedder or get_embedder(), get_settings()
    )


def found_ids(result) -> list[str]:
    return [candidate.claim.claim_id for candidate in result.candidates]


def test_bm25_ranks_shared_rare_words_first_and_stays_in_range():
    index = BM25Index(["hail dented the hood", "pipe burst in the kitchen", "the hood was fine"])
    scores = index.scores("hail on the hood")
    assert scores[0] > scores[2] > scores[1] == 0
    assert all(0 <= score <= 1 for score in scores)


def test_bm25_handles_empty_input():
    assert BM25Index([]).scores("anything") == []
    assert BM25Index(["some text"]).scores("the of and") == [0.0]


def test_fusion_prefers_items_ranked_well_in_both_lists():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["b", "d", "a"]])
    assert list(fused)[:2] == ["b", "a"]


def test_unknown_values_never_count_as_a_match():
    assert similarity(IncidentContext.UNKNOWN, IncidentContext.UNKNOWN) == 0
    assert similarity(DamageCategory.OTHER, DamageCategory.OTHER) == 0
    assert severity_similarity(Severity.UNKNOWN, Severity.UNKNOWN) == 0
    assert 0 < similarity(DamageCategory.FRONT_END, DamageCategory.REAR_END) < 1


def test_embeddings_are_repeatable_and_unit_length():
    embedder = HashingEmbedder(256)
    first, second = embedder.embed_documents(["Front bumper damage", "Front bumper damage"])
    assert first == second
    assert sum(value * value for value in first) == pytest.approx(1)


def test_restricted_claims_are_only_found_by_supervisors(session, claims):
    assert "HC-107" not in found_ids(search(session, claims["NEW-001"], scope("adjuster")))
    assert "HC-107" in found_ids(search(session, claims["NEW-001"], scope("supervisor")))


def test_search_stays_inside_the_users_regions(session, claims):
    found = found_ids(search(session, claims["NEW-001"], scope("supervisor", "west")))
    assert set(found) == {"HC-101", "HC-102", "HC-107"}


def test_search_only_covers_the_same_line_of_business(session, claims):
    assert found_ids(search(session, claims["NEW-002"], scope("admin"))) == []


def test_outcome_does_not_affect_relevance(session, claims):
    """Changing how a past claim was resolved must not change its score."""
    before = {
        c.claim.claim_id: c.score for c in search(session, claims["NEW-001"], scope()).candidates
    }
    past = session.get(Claim, "HC-101")
    past.resolution = {**past.resolution, "outcome": "denied", "settlement_amount": 0}
    session.flush()
    after = {
        c.claim.claim_id: c.score for c in search(session, claims["NEW-001"], scope()).candidates
    }
    session.rollback()
    assert after == pytest.approx(before)


def test_a_broken_embedder_falls_back_to_keywords_and_says_so(session, claims):
    class Broken:
        model = "broken"

        def embed_query(self, text):
            raise ConnectionError

    result = search(session, claims["NEW-001"], scope(), Broken())
    assert "HC-101" in found_ids(result)
    assert any("Semantic search was unavailable" in warning for warning in result.warnings)


def test_passages_from_another_embedding_model_are_reported(session, claims):
    other = HashingEmbedder(get_settings().embedding_dimensions)
    other.model = "another-model"
    index_claims([session.get(Claim, "HC-101")], other)
    session.flush()
    result = search(session, claims["NEW-001"], scope())
    session.rollback()
    assert "HC-101" in found_ids(result)
    assert any(warning.startswith("1 historical claims are not") for warning in result.warnings)


def test_every_claim_can_be_reindexed_at_once(session):
    def passages():
        rows = session.scalars(select(ClaimChunk)).all()
        return sorted((row.citation, row.content) for row in rows), {
            row.embedding_model for row in rows
        }

    before, _ = passages()
    session.expunge_all()
    other = HashingEmbedder(get_settings().embedding_dimensions)
    other.model = "another-model"
    index_claims(session.scalars(select(Claim).where(Claim.kind == "historical")).all(), other)
    session.flush()
    after, models = passages()
    session.rollback()
    assert after == before
    assert models == {"another-model"}


def test_ranking_metrics():
    ranked, relevant = ["a", "x", "b"], {"a": 3, "b": 1}
    assert precision_at_k(ranked, relevant, 3) == pytest.approx(2 / 3)
    assert recall_at_k(ranked, relevant, 1) == 0.5
    assert reciprocal_rank(["x", "a"], relevant) == 0.5
    assert ndcg_at_k(["a", "b"], relevant, 3) == 1
    assert ndcg_at_k(["b", "a"], relevant, 3) < 1
