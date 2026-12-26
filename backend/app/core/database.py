"""Database engine and session handling.

PostgreSQL with pgvector is the supported database. SQLite also works, with vectors
compared in Python, so tests and quick local runs need no database server.
"""

from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "migrations"
FIRST_REVISION = "0001"
UPGRADE_LOCK = 7_301_944  # Any number that nothing else in the database uses.


class Base(DeclarativeBase):
    pass


def build_engine(url: str) -> Engine:
    if not url.startswith("sqlite"):
        return create_engine(url, pool_pre_ping=True)

    # Wait for another writer to finish instead of failing at once.
    options: dict = {"connect_args": {"check_same_thread": False, "timeout": 15}}
    in_memory = url in ("sqlite://", "sqlite:///:memory:")
    if in_memory:
        options["poolclass"] = StaticPool
    engine = create_engine(url, **options)

    @event.listens_for(engine, "connect")
    def configure_connection(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")
        if not in_memory:
            connection.execute("PRAGMA journal_mode=WAL")  # Lets people read during a write.

    return engine


@lru_cache
def get_engine() -> Engine:
    return build_engine(get_settings().sqlalchemy_url)


def upgrade_schema(engine: Engine) -> None:
    """Create the tables, or bring an existing database up to date.

    Everything runs in one transaction, so a failed upgrade changes nothing.
    """
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR).replace("%", "%%"))
    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            # Several servers may start at once. The others wait here until the first is done.
            connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": UPGRADE_LOCK})
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        config.attributes["connection"] = connection
        tables = inspect(connection).get_table_names()
        if "claims" in tables and "alembic_version" not in tables:
            command.stamp(config, FIRST_REVISION)  # Made before migrations were added.
        command.upgrade(config, "head")


def open_session() -> Session:
    return sessionmaker(get_engine(), expire_on_commit=False)()


def get_session() -> Iterator[Session]:
    with open_session() as session:
        yield session
