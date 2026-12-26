import csv
import io
import json
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import Select, func, select, text

from app.api.deps import DbSession, Scope, require_right
from app.models import AuditEvent
from app.schemas.auth import AuditEntry, AuditPage
from app.services.audit import record_audit

router = APIRouter()
MAX_EXPORT_ROWS = 50_000


@dataclass
class AuditFilter:
    actor: Annotated[str, Query(max_length=255, description="Part of the person's email")] = ""
    resource: Annotated[str, Query(max_length=255, description="Part of the record's ID")] = ""
    action: Annotated[str, Query(max_length=64)] = ""
    since: date | None = None
    until: Annotated[date | None, Query(description="Includes this day")] = None
    denied_only: bool = False

    def apply(self, query: Select) -> Select:
        if self.actor:
            query = query.where(AuditEvent.actor.icontains(self.actor.strip(), autoescape=True))
        if self.resource:
            query = query.where(
                AuditEvent.resource.icontains(self.resource.strip(), autoescape=True)
            )
        if self.action:
            query = query.where(AuditEvent.action == self.action)
        if self.since:
            query = query.where(AuditEvent.at >= datetime.combine(self.since, time.min, UTC))
        if self.until:
            day_after = datetime.combine(self.until, time.min, UTC) + timedelta(days=1)
            query = query.where(AuditEvent.at < day_after)
        if self.denied_only:
            query = query.where(AuditEvent.allowed.is_(False))
        return query


@router.get("/audit", tags=["audit"])
def list_audit_events(
    session: DbSession,
    scope: Scope,
    filters: Annotated[AuditFilter, Depends()],
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AuditPage:
    require_right(session, scope, scope.can_read_audit_log, "audit.view", "audit")
    query = filters.apply(select(AuditEvent))
    total = session.scalar(select(func.count()).select_from(query.subquery()))
    events = session.scalars(query.order_by(AuditEvent.id.desc()).limit(limit).offset(offset))
    return AuditPage(items=[AuditEntry.model_validate(event) for event in events], total=total)


def _plain(value: object) -> str:
    """Text that a spreadsheet will not run as a formula."""
    text = str(value)
    return f"'{text}" if text.startswith(("=", "+", "-", "@", "\t", "\r")) else text


@router.get("/audit/export", tags=["audit"])
def export_audit_events(
    session: DbSession, scope: Scope, filters: Annotated[AuditFilter, Depends()]
) -> Response:
    """The newest matching events as a CSV file."""
    require_right(session, scope, scope.can_read_audit_log, "audit.export", "audit")
    record_audit(session, scope.actor, "audit.export", "audit")
    query = filters.apply(select(AuditEvent)).order_by(AuditEvent.id.desc()).limit(MAX_EXPORT_ROWS)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["time", "person", "action", "record", "result", "details"])
    for event in session.scalars(query):
        row = (
            event.at.isoformat(),
            event.actor,
            event.action,
            event.resource,
            "allowed" if event.allowed else "refused",
            json.dumps(event.details),
        )
        writer.writerow(map(_plain, row))
    return Response(
        # The mark at the start tells Excel that the file is UTF-8.
        "\ufeff" + buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="audit-log.csv"'},
    )


health_router = APIRouter(prefix="/health", tags=["health"])


@health_router.get("")
def health() -> dict[str, str]:
    return {"status": "ok"}


@health_router.get("/ready")
def ready(session: DbSession) -> dict[str, str]:
    """Fails when the database cannot be reached."""
    session.execute(text("SELECT 1"))
    return {"status": "ready"}
