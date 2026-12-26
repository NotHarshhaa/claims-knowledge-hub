"""Loading, indexing and importing claims."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.access import AccessScope, visible_claims
from app.models import Claim, ClaimChunk, Source
from app.schemas.claims import ClaimRecord
from app.services.embeddings import Embedder
from app.services.masking import mask_sensitive


def find_claim(session: Session, claim_id: str, scope: AccessScope) -> Claim | None:
    """Return the claim, or None if it does not exist or the user may not see it."""
    return session.scalar(
        select(Claim)
        .where(Claim.claim_id == claim_id, visible_claims(scope))
        .options(selectinload(Claim.sources))
    )


def find_source(session: Session, ref: str, scope: AccessScope) -> Source | None:
    return session.scalar(
        select(Source).join(Claim).where(Source.ref == ref, visible_claims(scope))
    )


def index_claims(claims: Sequence[Claim], embedder: Embedder) -> None:
    """Rebuild the search passages for historical claims."""
    passages = [
        (claim, citation, mask_sensitive(content, claim.claimant_name))
        for claim in claims
        for citation, content in (
            (claim.claim_id, f"{claim.title}. {claim.description} {claim.damage_description}"),
            *((source.ref, f"{source.title}. {source.content}") for source in claim.sources),
        )
    ]
    # Vectors come first, so a failed embedding call leaves the old passages in place and no
    # passage is ever saved without its vector.
    vectors = embedder.embed_documents([content for _, _, content in passages])
    for claim in claims:
        claim.chunks = []
    for (claim, citation, content), vector in zip(passages, vectors, strict=True):
        claim.chunks.append(
            ClaimChunk(
                citation=citation,
                content=content,
                embedding=vector,
                embedding_model=embedder.model,
            )
        )


def import_claims(
    session: Session, records: list[ClaimRecord], kind: str, embedder: Embedder, *, synthetic: bool
) -> list[str]:
    """Add claims that are not in the database yet and return their IDs."""
    ids = [record.claim_id for record in records]
    existing = set(session.scalars(select(Claim.claim_id).where(Claim.claim_id.in_(ids))))
    added: list[Claim] = []
    for record in records:
        if record.claim_id in existing:
            continue
        if kind == "historical" and record.resolution is None:
            raise ValueError(f"{record.claim_id} has no resolution, so it cannot be historical.")
        fields = record.model_dump(
            mode="json", exclude={"sources", "incident_date", "reported_date"}
        )
        claim = Claim(
            **fields,
            kind=kind,
            incident_date=record.incident_date,
            reported_date=record.reported_date,
            is_synthetic=synthetic,
            sources=[
                Source(**{**source.model_dump(mode="json"), "dated": source.dated})
                for source in record.sources
            ],
        )
        session.add(claim)
        added.append(claim)
    if kind == "historical" and added:
        index_claims(added, embedder)
    session.commit()
    return [claim.claim_id for claim in added]
