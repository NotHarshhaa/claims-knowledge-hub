from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select, text

from app.api.deps import DbSession, Scope
from app.models import AuditEvent
from app.schemas.auth import AuditEntry
from app.services.audit import record_audit

router = APIRouter()


@router.get("/audit", tags=["audit"])
def list_audit_events(
    session: DbSession,
    scope: Scope,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    denied_only: bool = False,
) -> list[AuditEntry]:
    if not scope.can_read_audit_log:
        record_audit(session, scope.actor, "audit.view", "audit", allowed=False)
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Only supervisors can read the audit log.")
    query = select(AuditEvent).order_by(AuditEvent.id.desc()).limit(limit)
    if denied_only:
        query = query.where(AuditEvent.allowed.is_(False))
    return [AuditEntry.model_validate(event) for event in session.scalars(query)]


health_router = APIRouter(prefix="/health", tags=["health"])


@health_router.get("")
def health() -> dict[str, str]:
    return {"status": "ok"}


@health_router.get("/ready")
def ready(session: DbSession) -> dict[str, str]:
    """Fails when the database cannot be reached."""
    session.execute(text("SELECT 1"))
    return {"status": "ready"}
