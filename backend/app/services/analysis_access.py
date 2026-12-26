"""Decides which saved analyses a user may open.

An analysis run by a supervisor can name restricted claims. Someone who may not see one
of those claims may not see the analysis either.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, defer

from app.core.access import AccessScope, visible_claims
from app.models import AnalysisRun, Claim


def _visible_ids(session: Session, claim_ids: set[str], scope: AccessScope) -> set[str]:
    return set(
        session.scalars(
            select(Claim.claim_id).where(Claim.claim_id.in_(claim_ids), visible_claims(scope))
        )
    )


def may_open(session: Session, run: AnalysisRun, scope: AccessScope) -> bool:
    needed = {run.claim_id, *run.referenced_claims}
    return needed == _visible_ids(session, needed, scope)


def visible_runs(session: Session, claim_ids: list[str], scope: AccessScope) -> list[AnalysisRun]:
    """Analyses of the given claims that the user may open, newest first."""
    runs = session.scalars(
        select(AnalysisRun)
        .where(AnalysisRun.claim_id.in_(claim_ids))
        .order_by(AnalysisRun.created_at.desc())
        .options(defer(AnalysisRun.result), defer(AnalysisRun.metrics))
    ).all()
    needed = {ref for run in runs for ref in (run.claim_id, *run.referenced_claims)}
    visible = _visible_ids(session, needed, scope)
    return [run for run in runs if {run.claim_id, *run.referenced_claims} <= visible]


def is_outdated(run: AnalysisRun, claim: Claim) -> bool:
    """Whether the claim, its notes or its evidence changed after the analysis."""
    return claim.updated_at is not None and claim.updated_at > run.created_at


def latest_visible_runs(
    session: Session, claim_ids: list[str], scope: AccessScope
) -> dict[str, AnalysisRun]:
    latest: dict[str, AnalysisRun] = {}
    for run in visible_runs(session, claim_ids, scope):
        latest.setdefault(run.claim_id, run)
    return latest
