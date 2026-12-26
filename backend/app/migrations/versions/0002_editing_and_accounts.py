"""Columns for editing claims, withdrawing evidence and managing accounts."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

Timestamp = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.add_column(
        "users", sa.Column("session_version", sa.Integer, nullable=False, server_default="1")
    )
    op.add_column(
        "users",
        sa.Column("must_change_password", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.add_column("claims", sa.Column("version", sa.Integer, nullable=False, server_default="1"))
    op.add_column("claims", sa.Column("updated_at", Timestamp))
    op.add_column("sources", sa.Column("sha256", sa.String(64)))
    op.add_column("sources", sa.Column("added_by", sa.String(255)))
    op.add_column("sources", sa.Column("added_at", Timestamp))
    op.add_column("sources", sa.Column("withdrawn_by", sa.String(255)))
    op.add_column("sources", sa.Column("withdrawn_at", Timestamp))
    op.create_index("ix_audit_events_actor", "audit_events", ["actor", "at"])


def downgrade() -> None:
    op.drop_index("ix_audit_events_actor", "audit_events")
    for column in ("withdrawn_at", "withdrawn_by", "added_at", "added_by", "sha256"):
        op.drop_column("sources", column)
    for column in ("updated_at", "version"):
        op.drop_column("claims", column)
    for column in ("must_change_password", "session_version"):
        op.drop_column("users", column)
