from datetime import date

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.database import MIGRATIONS_DIR, Base, build_engine, get_engine, upgrade_schema
from app.models import Claim, Source, User


@pytest.fixture
def engine(tmp_path):
    engine = build_engine(f"sqlite:///{tmp_path / 'old.db'}")
    yield engine
    engine.dispose()


def run_migrations(engine, action, revision):
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        action(config, revision)


def test_the_migrations_and_the_models_describe_the_same_tables(client):
    with get_engine().connect() as connection:
        # The vector index only exists on PostgreSQL, but the comparison looks for it everywhere.
        skip = set() if connection.dialect.name == "postgresql" else {"ix_claim_chunks_embedding"}
        context = MigrationContext.configure(
            connection,
            opts={"compare_type": True, "include_object": lambda _, name, *rest: name not in skip},
        )
        assert compare_metadata(context, Base.metadata) == []


def test_a_database_from_before_migrations_keeps_its_data(engine):
    run_migrations(engine, command.upgrade, "0001")
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version"))
        connection.execute(
            text(
                "INSERT INTO users VALUES ('a@example.test', 'A', 'hash', 'admin', '[\"west\"]', 1)"
            )
        )
        connection.execute(
            text(
                "INSERT INTO claims VALUES ('C-1', 'new', 'Old claim', 'auto', 'west', 'standard',"
                " 'N', 'P', 'Car', 'Here', '2026-01-02', '2026-01-03', 'd', 'dd', '{}', NULL,"
                " '[]', 0, NULL, '2026-01-03 00:00:00')"
            )
        )
        connection.execute(
            text(
                "INSERT INTO sources (ref, claim_id, source_type, title, content, facts)"
                " VALUES ('S-1', 'C-1', 'evidence', 'Report', '', '{}')"
            )
        )

    upgrade_schema(engine)
    upgrade_schema(engine)  # Starting the app again must be harmless.

    with Session(engine) as session:
        claim = session.get(Claim, "C-1")
        assert (claim.title, claim.incident_date, claim.version) == (
            "Old claim",
            date(2026, 1, 2),
            1,
        )
        assert [source.ref for source in claim.sources] == ["S-1"]
        assert session.get(Source, "S-1").withdrawn_at is None
        user = session.get(User, "a@example.test")
        assert (user.session_version, user.must_change_password) == (1, False)


def test_every_migration_can_be_undone(engine):
    run_migrations(engine, command.upgrade, "head")
    run_migrations(engine, command.downgrade, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]
