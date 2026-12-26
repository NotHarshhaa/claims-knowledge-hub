from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select

from app.api.deps import DbSession, Scope, VisibleClaim
from app.core.access import AccessScope, visible_claims
from app.core.config import get_settings
from app.models import AnalysisRun, Claim, Source
from app.schemas.claims import (
    ClaimAttributes,
    ClaimCreate,
    ClaimDetail,
    ClaimSummary,
    EvidenceType,
    Sensitivity,
    SourceSummary,
    SourceType,
)
from app.services.analysis_access import latest_visible_runs
from app.services.audit import record_audit
from app.services.evidence import ACCEPTED_TYPES, RejectedFile, extract_facts, read_file
from app.services.llm import LLMUsage, get_llm
from app.services.masking import mask_policy_number
from app.services.storage import get_storage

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
        "latest_review_decision": run.review_decision if run else None,
    }


def to_detail(claim: Claim, run: AnalysisRun | None, scope: AccessScope) -> ClaimDetail:
    # Adjusters need the claimant's details on open claims, but not on past ones.
    hide_identity = claim.kind == "historical" and not scope.can_see_personal_data
    return ClaimDetail(
        **summary_fields(claim, run),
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


@router.get("")
def list_claims(
    session: DbSession,
    scope: Scope,
    kind: Literal["new", "historical"] = "new",
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[ClaimSummary]:
    claims = session.scalars(
        select(Claim)
        .where(Claim.kind == kind, visible_claims(scope))
        .order_by(Claim.reported_date.desc(), Claim.claim_id)
        .limit(limit)
        .offset(offset)
    ).all()
    runs = latest_visible_runs(session, [claim.claim_id for claim in claims], scope)
    return [ClaimSummary(**summary_fields(c, runs.get(c.claim_id))) for c in claims]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_claim(body: ClaimCreate, session: DbSession, scope: Scope) -> ClaimDetail:
    if not scope.allows(body.region, body.sensitivity):
        reason = (
            "Only supervisors can create restricted claims."
            if body.sensitivity is Sensitivity.RESTRICTED and not scope.can_see_restricted
            else "You are not assigned to this region."
        )
        raise HTTPException(status.HTTP_403_FORBIDDEN, reason)
    fields = body.model_dump(mode="json", exclude={"incident_date", "reported_date"})
    claim = Claim(
        **fields,
        claim_id=f"CLM-{uuid4().hex[:8].upper()}",
        kind="new",
        incident_date=body.incident_date,
        reported_date=body.reported_date,
        created_by=scope.actor,
    )
    session.add(claim)
    record_audit(session, scope.actor, "claim.create", claim.claim_id)
    return to_detail(claim, None, scope)


@router.get("/{claim_id}")
def read_claim(claim: VisibleClaim, session: DbSession, scope: Scope) -> ClaimDetail:
    record_audit(session, scope.actor, "claim.view", claim.claim_id)
    run = latest_visible_runs(session, [claim.claim_id], scope).get(claim.claim_id)
    return to_detail(claim, run, scope)


@router.post("/{claim_id}/evidence", status_code=status.HTTP_201_CREATED)
def upload_evidence(
    claim: VisibleClaim,
    session: DbSession,
    scope: Scope,
    file: Annotated[UploadFile, File()],
    title: Annotated[str, Form(min_length=1, max_length=255)],
    evidence_type: Annotated[EvidenceType, Form()],
    description: Annotated[str, Form(max_length=4000)] = "",
) -> SourceSummary:
    if claim.kind != "new":
        raise HTTPException(status.HTTP_409_CONFLICT, "Resolved claims cannot be changed.")
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            f"The file is larger than {get_settings().max_upload_mb} MB.",
        )
    content_type = (file.content_type or "").split(";")[0].strip()
    try:
        text = read_file(data, content_type)
    except RejectedFile as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error

    content = "\n\n".join(part for part in (description.strip(), text) if part)
    ref = f"EV-{uuid4().hex[:8].upper()}"
    key = f"{claim.claim_id}/{ref}{ACCEPTED_TYPES[content_type][0]}"
    is_policy = evidence_type is EvidenceType.POLICY_DOCUMENT
    source = Source(
        ref=ref,
        claim_id=claim.claim_id,
        source_type=SourceType.POLICY_DOCUMENT if is_policy else SourceType.EVIDENCE,
        evidence_type=None if is_policy else evidence_type,
        title=title.strip(),
        content=content,
        facts=extract_facts(content, claim.claimant_name, get_llm(), LLMUsage()),
        storage_key=key,
        content_type=content_type,
    )
    get_storage().put(key, data, content_type)
    session.add(source)
    record_audit(session, scope.actor, "evidence.upload", ref, claim_id=claim.claim_id)
    return SourceSummary.model_validate(source)
