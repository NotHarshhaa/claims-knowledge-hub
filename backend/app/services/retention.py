"""Deletes old records. Nothing calls this on its own: see scripts/purge.py."""

from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import AnalysisRun, AuditEvent, Source
from app.models.tables import utcnow
from app.services.audit import record_audit
from app.services.storage import DocumentStorage

BATCH = 500  # Databases limit how many values one statement can hold.


@dataclass(frozen=True)
class Expired:
    analyses: list[str]
    documents: list[str]
    audit_events: list[int]


def find_expired(
    session: Session,
    *,
    analysis_days: int | None = None,
    withdrawn_days: int | None = None,
    audit_days: int | None = None,
) -> Expired:
    """List what is older than the given ages. An age of None keeps everything of that kind."""

    def older(column, key, days: int | None) -> list:
        if days is None:
            return []
        return list(session.scalars(select(key).where(column < utcnow() - timedelta(days=days))))

    return Expired(
        analyses=older(AnalysisRun.created_at, AnalysisRun.id, analysis_days),
        documents=older(Source.withdrawn_at, Source.ref, withdrawn_days),
        audit_events=older(AuditEvent.at, AuditEvent.id, audit_days),
    )


def delete_expired(session: Session, expired: Expired, storage: DocumentStorage) -> None:
    files = []
    for start in range(0, len(expired.documents), BATCH):
        refs = expired.documents[start : start + BATCH]
        keys = select(Source.storage_key).where(
            Source.ref.in_(refs), Source.storage_key.is_not(None)
        )
        files += session.scalars(keys)
    for key, values in (
        (AnalysisRun.id, expired.analyses),
        (Source.ref, expired.documents),
        (AuditEvent.id, expired.audit_events),
    ):
        for start in range(0, len(values), BATCH):
            session.execute(delete(key.class_).where(key.in_(values[start : start + BATCH])))
    record_audit(
        session,
        "scripts/purge.py",
        "data.purge",
        "database",
        analyses=len(expired.analyses),
        documents=len(expired.documents),
        audit_events=len(expired.audit_events),
    )
    # Files go last. If this stops half way, a file is left over but no record is broken.
    for key in files:
        storage.delete(key)
