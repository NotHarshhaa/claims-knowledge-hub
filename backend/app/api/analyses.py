from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import DbSession, Scope, VisibleClaim, not_found
from app.models import AnalysisRun, Claim
from app.models.tables import utcnow
from app.schemas.analysis import AnalysisDetail, AnalysisSummary, ReviewCreate
from app.schemas.claims import ClaimRecord
from app.services.analysis import analyze, referenced_claims
from app.services.analysis_access import is_outdated, may_open, visible_runs
from app.services.audit import record_audit

router = APIRouter(tags=["analyses"])
OUTDATED = "is_outdated"


def to_detail(session: Session, run: AnalysisRun) -> AnalysisDetail:
    # Read again, because the claim can have changed while a slow analysis was running.
    claim = session.get(Claim, run.claim_id, populate_existing=True)
    fields = {name: getattr(run, name) for name in AnalysisDetail.model_fields.keys() - {OUTDATED}}
    return AnalysisDetail(**fields, **{OUTDATED: is_outdated(run, claim)})


@router.post("/claims/{claim_id}/analyses", status_code=status.HTTP_201_CREATED)
def create_analysis(claim: VisibleClaim, session: DbSession, scope: Scope) -> AnalysisDetail:
    if claim.kind != "new":
        raise HTTPException(status.HTTP_409_CONFLICT, "Only new claims can be analyzed.")
    started = utcnow()
    result, metrics = analyze(session, ClaimRecord.model_validate(claim), scope)
    run = AnalysisRun(
        claim_id=claim.claim_id,
        created_by=scope.actor,
        created_at=started,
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
    return to_detail(session, run)


def _open_run(analysis_id: str, session: DbSession, scope: Scope, action: str) -> AnalysisRun:
    run = session.get(AnalysisRun, analysis_id)
    if run is None or not may_open(session, run, scope):
        raise not_found(session, scope, action, analysis_id)
    return run


@router.get("/claims/{claim_id}/analyses")
def list_analyses(claim: VisibleClaim, session: DbSession, scope: Scope) -> list[AnalysisSummary]:
    """Every analysis of the claim that the user may open, newest first."""
    return [
        AnalysisSummary.model_validate(run, from_attributes=True)
        for run in visible_runs(session, [claim.claim_id], scope)
    ]


@router.get("/analyses/{analysis_id}")
def read_analysis(analysis_id: str, session: DbSession, scope: Scope) -> AnalysisDetail:
    run = _open_run(analysis_id, session, scope, "analysis.view")
    record_audit(session, scope.actor, "analysis.view", run.id, claim_id=run.claim_id)
    return to_detail(session, run)


@router.post("/analyses/{analysis_id}/review")
def review_analysis(
    analysis_id: str, body: ReviewCreate, session: DbSession, scope: Scope
) -> AnalysisDetail:
    """Record the adjuster's verdict on the analysis. This does not decide the claim."""
    run = _open_run(analysis_id, session, scope, "analysis.review")
    run.review_decision = body.decision
    run.review_notes = body.notes.strip() or None
    run.reviewed_by = scope.actor
    run.reviewed_at = utcnow()
    record_audit(session, scope.actor, "analysis.review", run.id, decision=body.decision)
    return to_detail(session, run)
