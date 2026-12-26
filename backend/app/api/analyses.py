from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, Scope, VisibleClaim, not_found
from app.models import AnalysisRun
from app.schemas.analysis import AnalysisDetail, ReviewCreate
from app.schemas.claims import ClaimRecord
from app.services.analysis import analyze, referenced_claims
from app.services.analysis_access import may_open
from app.services.audit import record_audit

router = APIRouter(tags=["analyses"])


def to_detail(run: AnalysisRun) -> AnalysisDetail:
    return AnalysisDetail.model_validate(run, from_attributes=True)


@router.post("/claims/{claim_id}/analyses", status_code=status.HTTP_201_CREATED)
def create_analysis(claim: VisibleClaim, session: DbSession, scope: Scope) -> AnalysisDetail:
    if claim.kind != "new":
        raise HTTPException(status.HTTP_409_CONFLICT, "Only new claims can be analyzed.")
    result, metrics = analyze(session, ClaimRecord.model_validate(claim), scope)
    run = AnalysisRun(
        claim_id=claim.claim_id,
        created_by=scope.actor,
        retrieval_status=result.retrieval_status,
        result=result.model_dump(mode="json"),
        metrics=metrics.model_dump(mode="json"),
        referenced_claims=referenced_claims(result),
    )
    session.add(run)
    session.flush()
    record_audit(
        session,
        scope.actor,
        "analysis.run",
        run.id,
        claim_id=claim.claim_id,
        referenced=run.referenced_claims,
    )
    return to_detail(run)


def _open_run(analysis_id: str, session: DbSession, scope: Scope, action: str) -> AnalysisRun:
    run = session.get(AnalysisRun, analysis_id)
    if run is None or not may_open(session, run, scope):
        raise not_found(session, scope, action, analysis_id)
    return run


@router.get("/analyses/{analysis_id}")
def read_analysis(analysis_id: str, session: DbSession, scope: Scope) -> AnalysisDetail:
    run = _open_run(analysis_id, session, scope, "analysis.view")
    record_audit(session, scope.actor, "analysis.view", run.id, claim_id=run.claim_id)
    return to_detail(run)


@router.post("/analyses/{analysis_id}/review")
def review_analysis(
    analysis_id: str, body: ReviewCreate, session: DbSession, scope: Scope
) -> AnalysisDetail:
    """Record the adjuster's verdict on the analysis. This does not decide the claim."""
    run = _open_run(analysis_id, session, scope, "analysis.review")
    run.review_decision = body.decision
    run.review_notes = body.notes.strip() or None
    run.reviewed_by = scope.actor
    run.reviewed_at = datetime.now(UTC)
    record_audit(session, scope.actor, "analysis.review", run.id, decision=body.decision)
    return to_detail(run)
