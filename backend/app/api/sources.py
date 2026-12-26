import logging

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import DbSession, Scope, not_found
from app.models.tables import utcnow
from app.schemas.claims import SourceDetail, SourceSummary
from app.services.audit import record_audit
from app.services.claims import find_source, mark_changed
from app.services.evidence import ACCEPTED_TYPES
from app.services.masking import mask_sensitive
from app.services.storage import get_storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("/{ref}")
def read_source(ref: str, session: DbSession, scope: Scope) -> SourceDetail:
    source = find_source(session, ref, scope)
    if source is None:
        raise not_found(session, scope, "source.view", ref)
    claim = source.claim
    content = source.content
    if claim.kind == "historical" and not scope.can_see_personal_data:
        content = mask_sensitive(content, claim.claimant_name)
    record_audit(session, scope.actor, "source.view", ref, claim_id=claim.claim_id)
    return SourceDetail(
        **SourceSummary.model_validate(source).model_dump(),
        claim_id=claim.claim_id,
        claim_title=claim.title,
        content=content,
        has_file=source.storage_key is not None,
        can_withdraw=claim.kind == "new" and source.withdrawn_at is None,
    )


@router.post("/{ref}/withdraw")
def withdraw_source(ref: str, session: DbSession, scope: Scope) -> SourceSummary:
    """Take a note or document off a claim. It is kept for the analyses that already cite it."""
    source = find_source(session, ref, scope)
    if source is None:
        raise not_found(session, scope, "source.withdraw", ref)
    if source.claim.kind != "new":
        raise HTTPException(status.HTTP_409_CONFLICT, "Resolved claims cannot be changed.")
    if source.withdrawn_at is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "This document was already withdrawn.")
    source.withdrawn_at = utcnow()
    source.withdrawn_by = scope.actor
    mark_changed(session, source.claim)
    record_audit(session, scope.actor, "source.withdraw", ref, claim_id=source.claim_id)
    return SourceSummary.model_validate(source)


@router.get("/{ref}/file")
def download_file(ref: str, session: DbSession, scope: Scope) -> Response:
    source = find_source(session, ref, scope)
    if source is None or source.storage_key is None:
        raise not_found(session, scope, "source.download", ref)
    if source.claim.kind == "historical" and not scope.can_see_personal_data:
        # The original file cannot be masked, so adjusters only get the masked text.
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Only supervisors can download files from resolved claims."
        )
    try:
        data = get_storage().get(source.storage_key)
    except Exception as error:  # Each kind of storage raises its own errors.
        logger.exception("The file for %s could not be read", ref)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The file cannot be read right now."
        ) from error
    record_audit(session, scope.actor, "source.download", ref, claim_id=source.claim_id)
    extension = ACCEPTED_TYPES[source.content_type][0]
    return Response(
        data,
        media_type=source.content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{ref}{extension}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
