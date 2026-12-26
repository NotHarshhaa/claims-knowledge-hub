"""The tables as they were before migrations were added.

Databases made by those versions are marked as being at this point, not rebuilt.
"""

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

from app.core.config import get_settings

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

Timestamp = sa.DateTime(timezone=True)


def upgrade() -> None:
    is_postgres = op.get_bind().dialect.name == "postgresql"
    op.create_table(
        "users",
        sa.Column("email", sa.String(255), primary_key=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(32), nullable=False),
        sa.Column("regions", sa.JSON, nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
    )
    op.create_table(
        "claims",
        sa.Column("claim_id", sa.String(64), primary_key=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("line_of_business", sa.String(32), nullable=False),
        sa.Column("region", sa.String(32), nullable=False),
        sa.Column("sensitivity", sa.String(16), nullable=False),
        sa.Column("claimant_name", sa.String(255), nullable=False),
        sa.Column("policy_number", sa.String(64), nullable=False),
        sa.Column("asset", sa.String(255), nullable=False),
        sa.Column("location", sa.String(255), nullable=False),
        sa.Column("incident_date", sa.Date, nullable=False),
        sa.Column("reported_date", sa.Date, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("damage_description", sa.Text, nullable=False),
        sa.Column("attributes", sa.JSON, nullable=False),
        sa.Column("resolution", sa.JSON),
        sa.Column("investigation_steps", sa.JSON, nullable=False),
        sa.Column("is_synthetic", sa.Boolean, nullable=False),
        sa.Column("created_by", sa.String(255)),
        sa.Column("created_at", Timestamp, nullable=False),
    )
    op.create_index("ix_claims_scope", "claims", ["kind", "line_of_business", "region"])
    op.create_table(
        "sources",
        sa.Column("ref", sa.String(64), primary_key=True),
        sa.Column("claim_id", sa.String(64), sa.ForeignKey("claims.claim_id"), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("evidence_type", sa.String(48)),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("dated", sa.Date),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("facts", sa.JSON, nullable=False),
        sa.Column("storage_key", sa.String(512)),
        sa.Column("content_type", sa.String(128)),
    )
    op.create_index("ix_sources_claim_id", "sources", ["claim_id"])
    op.create_table(
        "claim_chunks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("claim_id", sa.String(64), sa.ForeignKey("claims.claim_id"), nullable=False),
        sa.Column("citation", sa.String(64), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("embedding_model", sa.String(128), nullable=False),
        sa.Column(
            "embedding",
            Vector(get_settings().embedding_dimensions) if is_postgres else sa.JSON(),
            nullable=False,
        ),
    )
    op.create_index("ix_claim_chunks_claim_id", "claim_chunks", ["claim_id"])
    if is_postgres:
        op.create_index(
            "ix_claim_chunks_embedding",
            "claim_chunks",
            ["embedding"],
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        )
    op.create_table(
        "analysis_runs",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("claim_id", sa.String(64), sa.ForeignKey("claims.claim_id"), nullable=False),
        sa.Column("created_by", sa.String(255), nullable=False),
        sa.Column("created_at", Timestamp, nullable=False),
        sa.Column("retrieval_status", sa.String(32), nullable=False),
        sa.Column("result", sa.JSON, nullable=False),
        sa.Column("metrics", sa.JSON, nullable=False),
        sa.Column("referenced_claims", sa.JSON, nullable=False),
        sa.Column("review_decision", sa.String(32)),
        sa.Column("review_notes", sa.Text),
        sa.Column("reviewed_by", sa.String(255)),
        sa.Column("reviewed_at", Timestamp),
    )
    op.create_index("ix_analysis_runs_claim_id", "analysis_runs", ["claim_id"])
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("at", Timestamp, nullable=False),
        sa.Column("actor", sa.String(255), nullable=False),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource", sa.String(255), nullable=False),
        sa.Column("allowed", sa.Boolean, nullable=False),
        sa.Column("details", sa.JSON, nullable=False),
    )
    op.create_index("ix_audit_events_at", "audit_events", ["at"])


def downgrade() -> None:
    for table in ("audit_events", "analysis_runs", "claim_chunks", "sources", "claims", "users"):
        op.drop_table(table)
