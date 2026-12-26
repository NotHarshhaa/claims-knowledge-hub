"""Runs migrations on the connection that `app.core.database` passes in."""

from alembic import context

from app import models  # noqa: F401  (registers the tables)
from app.core.database import Base, get_engine


def run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        # SQLite cannot change a column in place, so Alembic copies the table instead.
        render_as_batch=connection.dialect.name == "sqlite",
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


connection = context.config.attributes.get("connection")
if connection is not None:
    run(connection)
else:  # Started from the alembic command line.
    with get_engine().begin() as own_connection:
        run(own_connection)
