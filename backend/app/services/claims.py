"""Finding, changing, resolving, indexing and importing claims."""

import re
from collections.abc import Sequence
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy import Select, or_, select, update
from sqlalchemy.orm import Session, selectinload
from sqlalchemy.orm.exc import StaleDataError

from app.agents.claim_analyzer import analyze_claim
from app.agents.investigation_planner import STEPS
from app.agents.wording import label
from app.core.access import AccessScope, visible_claims
from app.models import Claim, ClaimChunk, Source
from app.models.tables import utcnow
from app.schemas.claims import (
    ClaimEdit,
    ClaimRecord,
    ImportProblem,
    LiabilityContext,
    Resolution,
    ResolutionCreate,
    SourceType,
)
from app.services.embeddings import Embedder
from app.services.llm import LLMClient, LLMUsage
from app.services.masking import mask_sensitive


class InvalidOutcome(ValueError):
    """The outcome does not fit the claim. The message is safe to show to the user."""


MAX_SEARCH_WORDS = 8
_IDENTIFIER = re.compile(r"[A-Za-z0-9._-]{1,64}")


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


def search_claims(
    scope: AccessScope,
    kind: str,
    text: str = "",
    line_of_business: str | None = None,
    region: str | None = None,
) -> Select[tuple[Claim]]:
    """Claims the user may see that contain every word of the text."""
    columns = [
        Claim.claim_id,
        Claim.title,
        Claim.location,
        Claim.asset,
        Claim.description,
        Claim.damage_description,
    ]
    if kind == "new" or scope.can_see_personal_data:
        # Searching a hidden name would reveal it, even though the page does not show it.
        columns += [Claim.claimant_name, Claim.policy_number]
    query = select(Claim).where(Claim.kind == kind, visible_claims(scope))
    for word in text.split()[:MAX_SEARCH_WORDS]:
        query = query.where(or_(*(column.icontains(word, autoescape=True) for column in columns)))
    if line_of_business:
        query = query.where(Claim.line_of_business == line_of_business)
    if region:
        query = query.where(Claim.region == region)
    return query


def new_reference(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:8].upper()}"


def mark_changed(session: Session, claim: Claim) -> None:
    """Note that the claim's documents changed, which makes earlier analyses out of date.

    The claim's version stays the same, so someone who is editing its fields can still save.
    """
    session.execute(
        update(Claim)
        .where(Claim.claim_id == claim.claim_id)
        .values(updated_at=utcnow())
        .execution_options(synchronize_session=False)
    )
    session.expire(claim, ["updated_at"])


def edit_claim(session: Session, claim: Claim, edit: ClaimEdit) -> list[str]:
    """Apply the changes and return the names of the fields that changed."""
    if edit.version != claim.version:
        raise StaleDataError
    values = edit.model_dump(exclude={"version", "attributes"})
    # Fields that were not sent keep their value, so an edit never clears what it does not show.
    values["attributes"] = claim.attributes | edit.attributes.model_dump(
        mode="json", exclude_unset=True
    )
    changed = [name for name, value in values.items() if getattr(claim, name) != value]
    for name in changed:
        setattr(claim, name, values[name])
    if changed:
        claim.updated_at = utcnow()
    return changed


def resolve_claim(
    claim: Claim, resolution: ResolutionCreate, embedder: Embedder, llm: LLMClient | None
) -> None:
    """Turn an open claim into a resolved one that later claims are compared with."""
    record = ClaimRecord.model_validate(claim)
    for step in resolution.investigation_steps:
        if step.code not in STEPS:
            raise InvalidOutcome(f"Unknown investigation step: {step.code}.")
        if step.source_ref not in record.citations:
            raise InvalidOutcome(f"{step.source_ref} is not a document on this claim.")
    if resolution.resolved_date < claim.incident_date:
        raise InvalidOutcome("The claim cannot have been resolved before the date of loss.")

    # Matching relies on these, so whatever the text says is saved while the file is at hand.
    attributes = analyze_claim(record, llm, LLMUsage()).attributes
    attributes.liability_context = LiabilityContext(resolution.liability_context)
    if (applied := resolution.applied_exclusion) and applied not in attributes.policy_exclusions:
        attributes.policy_exclusions = sorted([*attributes.policy_exclusions, applied])

    claim.attributes = attributes.model_dump(mode="json")
    claim.resolution = Resolution(
        **resolution.model_dump(exclude={"investigation_steps", "liability_context"})
    ).model_dump(mode="json")
    claim.investigation_steps = [
        step.model_dump(mode="json") for step in resolution.investigation_steps
    ]
    claim.kind = "historical"
    claim.updated_at = utcnow()
    index_claims([claim], embedder)


def reopen_claim(claim: Claim, reason: str, actor: str) -> None:
    """Make a resolved claim open again. The earlier outcome is kept as a note."""
    earlier = claim.resolution or {}
    claim.sources.append(
        Source(
            ref=new_reference("IN"),
            source_type=SourceType.INVESTIGATION_NOTE,
            title="Claim reopened",
            dated=utcnow().date(),
            content=f"Reason: {reason}\n\nEarlier outcome: "
            f"{label(earlier.get('outcome', 'unknown'))}. {earlier.get('summary', '')}".strip(),
            facts={},
            added_by=actor,
        )
    )
    claim.kind = "new"
    claim.resolution = None
    claim.investigation_steps = []
    claim.chunks = []
    claim.updated_at = utcnow()


def _problem_with(record: ClaimRecord, kind: str) -> str | None:
    refs = [source.ref for source in record.sources]
    if not all(_IDENTIFIER.fullmatch(value) for value in (record.claim_id, *refs)):
        return "IDs can only contain letters, digits, dots, dashes and underscores, up to 64."
    if record.claim_id in refs or len(set(refs)) < len(refs):
        return "Two sources have the same ref."
    if record.reported_date < record.incident_date:
        return "The reported date is before the date of loss."
    if kind == "historical" and record.resolution is None:
        return "A resolved claim needs a resolution."
    if any(step.source_ref not in record.citations for step in record.investigation_steps):
        return "An investigation step cites a source that is not part of the claim."
    return None


def check_claims(
    session: Session, items: list, kind: str
) -> tuple[list[ClaimRecord], list[str], list[ImportProblem]]:
    """Sort raw claims into those that can be added, those already here, and problems."""
    records: list[ClaimRecord] = []
    problems: list[ImportProblem] = []
    for number, item in enumerate(items, start=1):
        name = item.get("claim_id") if isinstance(item, dict) else None
        name = str(name or f"Claim {number}")[:64]
        try:
            record = ClaimRecord.model_validate(item)
        except ValidationError as error:
            first = error.errors(include_url=False, include_input=False)[0]
            place = " ".join(str(part) for part in first["loc"])
            problems.append(ImportProblem(claim=name, message=f"{place}: {first['msg']}"))
            continue
        if message := _problem_with(record, kind):
            problems.append(ImportProblem(claim=name, message=message))
        elif record.claim_id in {other.claim_id for other in records}:
            problems.append(ImportProblem(claim=name, message="This ID is in the file twice."))
        else:
            records.append(record)

    ids = [record.claim_id for record in records]
    existing = set(session.scalars(select(Claim.claim_id).where(Claim.claim_id.in_(ids))))
    fresh = [record for record in records if record.claim_id not in existing]
    owners = {}
    for record in fresh:
        for source in record.sources:
            if source.ref in owners:
                message = f"{source.ref} is also used by {owners[source.ref]}."
                problems.append(ImportProblem(claim=record.claim_id, message=message))
            owners[source.ref] = record.claim_id
    for ref in session.scalars(select(Source.ref).where(Source.ref.in_(owners))):
        message = f"{ref} is already used by a claim in the database."
        problems.append(ImportProblem(claim=owners[ref], message=message))
    return fresh, sorted(existing), problems


def save_claims(
    session: Session, records: list[ClaimRecord], kind: str, embedder: Embedder, *, synthetic: bool
) -> list[str]:
    """Add checked claims. The caller commits."""
    added: list[Claim] = []
    for record in records:
        fields = record.model_dump(
            mode="json", exclude={"sources", "incident_date", "reported_date"}
        )
        if kind == "new":
            fields |= {"resolution": None, "investigation_steps": []}
        added.append(
            Claim(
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
        )
    session.add_all(added)
    if kind == "historical" and added:
        index_claims(added, embedder)
    return [claim.claim_id for claim in added]


def import_claims(
    session: Session, items: list, kind: str, embedder: Embedder, *, synthetic: bool
) -> list[str]:
    """Add claims that are not in the database yet and return their IDs."""
    records, _, problems = check_claims(session, items, kind)
    if problems:
        raise ValueError(" ".join(f"{item.claim}: {item.message}" for item in problems))
    added = save_claims(session, records, kind, embedder, synthetic=synthetic)
    session.commit()
    return added
