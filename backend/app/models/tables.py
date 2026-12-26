"""Database tables."""

from datetime import UTC, date, datetime
from uuid import uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    TypeDecorator,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import get_settings
from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator):
    """A timestamp that keeps its timezone on SQLite, which would otherwise drop it."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value: datetime | None, dialect) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def new_id() -> str:
    return str(uuid4())


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32))
    regions: Mapped[list[str]] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(default=True)
    # Raising this ends every session the user has. Access tokens carry the number.
    session_version: Mapped[int] = mapped_column(default=1, server_default="1")
    must_change_password: Mapped[bool] = mapped_column(default=False, server_default=false())


class Claim(Base):
    __tablename__ = "claims"
    __table_args__ = (Index("ix_claims_scope", "kind", "line_of_business", "region"),)

    claim_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(255))
    line_of_business: Mapped[str] = mapped_column(String(32))
    region: Mapped[str] = mapped_column(String(32))
    sensitivity: Mapped[str] = mapped_column(String(16), default="standard")
    claimant_name: Mapped[str] = mapped_column(String(255))
    policy_number: Mapped[str] = mapped_column(String(64))
    asset: Mapped[str] = mapped_column(String(255))
    location: Mapped[str] = mapped_column(String(255))
    incident_date: Mapped[date] = mapped_column(Date)
    reported_date: Mapped[date] = mapped_column(Date)
    description: Mapped[str] = mapped_column(Text)
    damage_description: Mapped[str] = mapped_column(Text)
    attributes: Mapped[dict] = mapped_column(JSON, default=dict)
    resolution: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))
    investigation_steps: Mapped[list[dict]] = mapped_column(JSON, default=list)
    is_synthetic: Mapped[bool] = mapped_column(default=False)
    created_by: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    # Raised on every change, so two people cannot overwrite each other without noticing.
    version: Mapped[int] = mapped_column(default=1, server_default="1")
    # When the claim, its notes or its evidence last changed. An older analysis is out of date.
    updated_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    __mapper_args__ = {"version_id_col": version}

    # Withdrawn sources are left out here, which keeps them out of every analysis.
    sources: Mapped[list["Source"]] = relationship(
        primaryjoin="and_(Claim.claim_id == Source.claim_id, Source.withdrawn_at.is_(None))",
        back_populates="claim",
        cascade="save-update, merge",
        order_by="Source.ref",
    )
    chunks: Mapped[list["ClaimChunk"]] = relationship(
        back_populates="claim", cascade="all, delete-orphan"
    )


class Source(Base):
    """An investigation note, policy document or evidence item that can be cited."""

    __tablename__ = "sources"

    ref: Mapped[str] = mapped_column(String(64), primary_key=True)
    claim_id: Mapped[str] = mapped_column(ForeignKey("claims.claim_id"), index=True)
    source_type: Mapped[str] = mapped_column(String(32))
    evidence_type: Mapped[str | None] = mapped_column(String(48))
    title: Mapped[str] = mapped_column(String(255))
    dated: Mapped[date | None] = mapped_column(Date)
    content: Mapped[str] = mapped_column(Text, default="")
    facts: Mapped[dict] = mapped_column(JSON, default=dict)
    storage_key: Mapped[str | None] = mapped_column(String(512))
    content_type: Mapped[str | None] = mapped_column(String(128))
    sha256: Mapped[str | None] = mapped_column(String(64))
    added_by: Mapped[str | None] = mapped_column(String(255))
    added_at: Mapped[datetime | None] = mapped_column(UtcDateTime, default=utcnow)
    # A withdrawn source is kept, so older analyses that cite it can still be checked.
    withdrawn_by: Mapped[str | None] = mapped_column(String(255))
    withdrawn_at: Mapped[datetime | None] = mapped_column(UtcDateTime)

    claim: Mapped[Claim] = relationship(back_populates="sources")


class ClaimChunk(Base):
    """A searchable passage of a historical claim."""

    __tablename__ = "claim_chunks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    claim_id: Mapped[str] = mapped_column(ForeignKey("claims.claim_id"), index=True)
    # The source this passage came from, or the claim ID for the claim's own description.
    citation: Mapped[str] = mapped_column(String(64))
    content: Mapped[str] = mapped_column(Text)
    embedding_model: Mapped[str] = mapped_column(String(128))
    embedding: Mapped[list[float]] = mapped_column(
        Vector(get_settings().embedding_dimensions).with_variant(JSON(), "sqlite")
    )

    claim: Mapped[Claim] = relationship(back_populates="chunks")


Index(
    "ix_claim_chunks_embedding",
    ClaimChunk.embedding,
    postgresql_using="hnsw",
    postgresql_ops={"embedding": "vector_cosine_ops"},
).ddl_if(dialect="postgresql")


class AnalysisRun(Base):
    __tablename__ = "analysis_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    claim_id: Mapped[str] = mapped_column(ForeignKey("claims.claim_id"), index=True)
    created_by: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    retrieval_status: Mapped[str] = mapped_column(String(32))
    result: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    # Every historical claim named in the result. A viewer must be allowed to see all of them.
    referenced_claims: Mapped[list[str]] = mapped_column(JSON, default=list)
    review_decision: Mapped[str | None] = mapped_column(String(32))
    review_notes: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[str | None] = mapped_column(String(255))
    reviewed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (Index("ix_audit_events_actor", "actor", "at"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    at: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow, index=True)
    actor: Mapped[str] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(64))
    resource: Mapped[str] = mapped_column(String(255))
    allowed: Mapped[bool] = mapped_column(default=True)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
