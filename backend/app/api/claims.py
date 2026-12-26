import hashlib
import json
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import DbSession, Scope, VisibleClaim, require_right
from app.core.access import AccessScope
from app.core.config import get_settings
from app.models import AnalysisRun, Claim, Source
from app.schemas.claims import (
    ClaimAttributes,
    ClaimCreate,
    ClaimDetail,
    ClaimEdit,
    ClaimPage,
    ClaimSummary,
    EvidenceType,
    ImportReport,
    LineOfBusiness,
    NoteCreate,
    Region,
    ReopenCreate,
    ResolutionCreate,
    Sensitivity,
    SourceSummary,
    SourceType,
    not_in_future,
)
from app.services.analysis_access import is_outdated, latest_visible_runs
from app.services.audit import record_audit
from app.services.claims import (
    InvalidOutcome,
    check_claims,
    edit_claim,
    mark_changed,
    new_reference,
    reopen_claim,
    resolve_claim,
    save_claims,
    search_claims,
)
from app.services.embeddings import get_embedder
from app.services.evidence import (
    ACCEPTED_TYPES,
    RejectedFile,
    describe_photo,
    extract_facts,
    read_file,
)
from app.services.llm import LLMUsage, get_llm
from app.services.malware import ScannerUnavailable, find_malware
from app.services.masking import mask_policy_number
from app.services.storage import get_storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/claims", tags=["claims"])


def summary_fields(claim: Claim, run: AnalysisRun | None) -> dict:
    return {
        "claim_id": claim.claim_id,
        "kind": claim.kind,
        "title": claim.title,
        "line_of_business": claim.line_of_business,
        "region": claim.region,
        "sensitivity": claim.sensitivity,
        "location": claim.location,
        "incident_date": claim.incident_date,
        "reported_date": claim.reported_date,
        "is_synthetic": claim.is_synthetic,
        "outcome": claim.resolution["outcome"] if claim.resolution else None,
        "latest_analysis_id": run.id if run else None,
        "latest_analysis_status": run.retrieval_status if run else None,
        "latest_analysis_is_outdated": run is not None and is_outdated(run, claim),
        "latest_review_decision": run.review_decision if run else None,
    }


def to_detail(claim: Claim, run: AnalysisRun | None, scope: AccessScope) -> ClaimDetail:
    # Adjusters need the claimant's details on open claims, but not on past ones.
    hide_identity = claim.kind == "historical" and not scope.can_see_personal_data
    return ClaimDetail(
        **summary_fields(claim, run),
        version=claim.version,
        claimant_name="Withheld" if hide_identity else claim.claimant_name,
        policy_number=mask_policy_number(claim.policy_number)
        if hide_identity
        else claim.policy_number,
        asset=claim.asset,
        description=claim.description,
        damage_description=claim.damage_description,
        attributes=ClaimAttributes.model_validate(claim.attributes),
        resolution=claim.resolution,
        sources=[SourceSummary.model_validate(source) for source in claim.sources],
    )


def with_latest_run(session: Session, claim: Claim, scope: AccessScope) -> ClaimDetail:
    run = latest_visible_runs(session, [claim.claim_id], scope).get(claim.claim_id)
    return to_detail(claim, run, scope)


def require_place(scope: AccessScope, region: str, sensitivity: str) -> None:
    """Refuse to put a claim where the user could not see it."""
    if scope.allows(region, sensitivity):
        return
    reason = (
        "Only supervisors can create restricted claims."
        if sensitivity == Sensitivity.RESTRICTED and not scope.can_see_restricted
        else "You are not assigned to this region."
    )
    raise HTTPException(status.HTTP_403_FORBIDDEN, reason)


def require_open(claim: Claim) -> None:
    if claim.kind != "new":
        raise HTTPException(status.HTTP_409_CONFLICT, "Resolved claims cannot be changed.")


@contextmanager
def indexing(session: Session) -> Iterator[None]:
    """Save nothing when a claim cannot be made searchable."""
    try:
        yield
    except InvalidOutcome as error:
        session.rollback()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    except Exception as error:  # Embedding providers raise several unrelated error types.
        session.rollback()
        logger.exception("The claims could not be indexed")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The claims could not be made searchable, so nothing was saved. Try again later.",
        ) from error


@router.get("")
def list_claims(
    session: DbSession,
    scope: Scope,
    kind: Literal["new", "historical"] = "new",
    q: Annotated[str, Query(max_length=200, description="Words that must all appear")] = "",
    line_of_business: LineOfBusiness | None = None,
    region: Region | None = None,
    sort: Literal["newest", "oldest"] = "newest",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ClaimPage:
    query = search_claims(scope, kind, q, line_of_business, region)
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    reported = Claim.reported_date.desc() if sort == "newest" else Claim.reported_date
    claims = session.scalars(
        query.order_by(reported, Claim.claim_id).limit(limit).offset(offset)
    ).all()
    runs = latest_visible_runs(session, [claim.claim_id for claim in claims], scope)
    items = [ClaimSummary(**summary_fields(claim, runs.get(claim.claim_id))) for claim in claims]
    return ClaimPage(items=items, total=total)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_claim(body: ClaimCreate, session: DbSession, scope: Scope) -> ClaimDetail:
    require_place(scope, body.region, body.sensitivity)
    fields = body.model_dump(mode="json", exclude={"incident_date", "reported_date"})
    claim = Claim(
        **fields,
        claim_id=new_reference("CLM"),
        kind="new",
        incident_date=body.incident_date,
        reported_date=body.reported_date,
        created_by=scope.actor,
    )
    session.add(claim)
    record_audit(session, scope.actor, "claim.create", claim.claim_id)
    return to_detail(claim, None, scope)


def _read_claims(file: UploadFile) -> list:
    try:
        items = json.loads(file.file.read())["claims"]
    except (ValueError, KeyError, TypeError, RecursionError):
        items = None
    if not isinstance(items, list) or not items:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            'The file must be JSON with a list of claims, like {"claims": [...]}.',
        )
    return items


@router.post("/import")
def import_file(
    session: DbSession,
    scope: Scope,
    file: Annotated[UploadFile, File(description='JSON: {"claims": [...]}')],
    kind: Annotated[Literal["new", "historical"], Form()] = "historical",
    check_only: Annotated[bool, Form()] = False,
) -> ImportReport:
    """Add claims from a file. If any claim has a problem, none of them is saved."""
    require_right(session, scope, scope.can_administer, "claim.import", "import")
    records, skipped, problems = check_claims(session, _read_claims(file), kind)
    added = [record.claim_id for record in records]
    saved = not check_only and not problems and bool(records)
    if saved:
        with indexing(session):
            save_claims(session, records, kind, get_embedder(), synthetic=False)
        record_audit(session, scope.actor, "claim.import", kind, claims=added)
    return ImportReport(saved=saved, added=added, skipped=skipped, problems=problems)


@router.get("/{claim_id}")
def read_claim(claim: VisibleClaim, session: DbSession, scope: Scope) -> ClaimDetail:
    record_audit(session, scope.actor, "claim.view", claim.claim_id)
    return with_latest_run(session, claim, scope)


@router.put("/{claim_id}")
def update_claim(
    body: ClaimEdit, claim: VisibleClaim, session: DbSession, scope: Scope
) -> ClaimDetail:
    require_open(claim)
    require_place(scope, body.region, body.sensitivity)
    changed = edit_claim(session, claim, body)
    if changed:
        record_audit(session, scope.actor, "claim.edit", claim.claim_id, fields=changed)
    return with_latest_run(session, claim, scope)


@router.post("/{claim_id}/resolution")
def resolve(
    body: ResolutionCreate, claim: VisibleClaim, session: DbSession, scope: Scope
) -> ClaimDetail:
    """Record the decision made on a claim, and compare later claims with it from now on."""
    require_right(session, scope, scope.can_record_outcomes, "claim.resolve", claim.claim_id)
    require_open(claim)
    with indexing(session):
        resolve_claim(claim, body, get_embedder(), get_llm())
    record_audit(session, scope.actor, "claim.resolve", claim.claim_id, outcome=body.outcome)
    return with_latest_run(session, claim, scope)


@router.post("/{claim_id}/reopen")
def reopen(
    body: ReopenCreate, claim: VisibleClaim, session: DbSession, scope: Scope
) -> ClaimDetail:
    require_right(session, scope, scope.can_record_outcomes, "claim.reopen", claim.claim_id)
    if claim.kind != "historical":
        raise HTTPException(status.HTTP_409_CONFLICT, "This claim is already open.")
    reopen_claim(claim, body.reason, scope.actor)
    record_audit(session, scope.actor, "claim.reopen", claim.claim_id)
    return with_latest_run(session, claim, scope)


@router.post("/{claim_id}/notes", status_code=status.HTTP_201_CREATED)
def add_note(
    body: NoteCreate, claim: VisibleClaim, session: DbSession, scope: Scope
) -> SourceSummary:
    require_open(claim)
    source = Source(
        ref=new_reference("IN"),
        claim_id=claim.claim_id,
        source_type=SourceType.INVESTIGATION_NOTE,
        title=body.title,
        dated=body.dated or date.today(),
        content=body.content,
        facts=extract_facts(body.content, claim.claimant_name, get_llm(), LLMUsage()),
        added_by=scope.actor,
    )
    session.add(source)
    mark_changed(session, claim)
    record_audit(session, scope.actor, "note.add", source.ref, claim_id=claim.claim_id)
    return SourceSummary.model_validate(source)


def _read_upload(file: UploadFile) -> tuple[bytes, str, str]:
    """Check an uploaded file and return its bytes, type and text."""
    limit = get_settings().max_upload_mb
    data = file.file.read(limit * 1024 * 1024 + 1)
    if len(data) > limit * 1024 * 1024:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, f"The file is larger than {limit} MB."
        )
    if not data:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The file is empty.")
    content_type = (file.content_type or "").split(";")[0].strip()
    try:
        # The scan comes first, so an infected file never reaches the PDF reader.
        threat = find_malware(data)
        text = "" if threat else read_file(data, content_type)
    except RejectedFile as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    except ScannerUnavailable as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The file could not be checked for malware, so it was not saved. Try again later.",
        ) from error
    if threat:
        logger.warning("Refused an upload that contains %s", threat)
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "The file contains malware and was not saved."
        )
    return data, content_type, text


@router.post("/{claim_id}/evidence", status_code=status.HTTP_201_CREATED)
def upload_evidence(
    claim: VisibleClaim,
    session: DbSession,
    scope: Scope,
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=1, max_length=255)],
    evidence_type: Annotated[EvidenceType, Form()],
    description: Annotated[str, Form(max_length=4000)] = "",
    dated: Annotated[date | None, Form()] = None,
) -> SourceSummary:
    require_open(claim)
    try:
        not_in_future(dated)
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    data, content_type, text = _read_upload(file)
    digest = hashlib.sha256(data).hexdigest()
    if same := next((item for item in claim.sources if item.sha256 == digest), None):
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"This file is already on the claim as {same.ref}."
        )

    llm = get_llm()
    if llm and get_settings().read_photos and content_type.startswith("image/"):
        text = describe_photo(data, content_type, llm, LLMUsage())
    content = "\n\n".join(part for part in (description.strip(), text) if part)
    ref = new_reference("EV")
    key = f"{claim.claim_id}/{ref}{ACCEPTED_TYPES[content_type][0]}"
    is_policy = evidence_type is EvidenceType.POLICY_DOCUMENT
    source = Source(
        ref=ref,
        claim_id=claim.claim_id,
        source_type=SourceType.POLICY_DOCUMENT if is_policy else SourceType.EVIDENCE,
        evidence_type=None if is_policy else evidence_type,
        title=title.strip(),
        dated=dated,
        content=content,
        facts=extract_facts(content, claim.claimant_name, llm, LLMUsage()),
        storage_key=key,
        content_type=content_type,
        sha256=digest,
        added_by=scope.actor,
    )
    get_storage().put(key, data, content_type)
    try:
        session.add(source)
        mark_changed(session, claim)
        record_audit(session, scope.actor, "evidence.upload", ref, claim_id=claim.claim_id)
    except Exception:
        get_storage().delete(key)  # Do not keep a file that no record points to.
        raise
    return SourceSummary.model_validate(source)
