"""Test setup. Uses in-memory SQLite, or PostgreSQL when TEST_DATABASE_URL is set."""

import os
import secrets
import tempfile
from pathlib import Path

PASSWORD = secrets.token_urlsafe(12)
_storage = tempfile.TemporaryDirectory()

# Settings are cached on first use, so these must be set before the app is imported.
os.environ |= {
    "APP_ENV": "development",
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL", "sqlite://"),
    "LLM_PROVIDER": "offline",
    "EMBEDDING_PROVIDER": "offline",
    "RERANKER": "structured",
    "STORAGE_BACKEND": "local",
    "SEED_DEMO_DATA": "true",
    "DEMO_USER_PASSWORD": PASSWORD,
    "OTEL_EXPORTER_OTLP_ENDPOINT": "",
    "LANGFUSE_PUBLIC_KEY": "",
}

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import make_url  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, get_engine, open_session  # noqa: E402
from app.main import app  # noqa: E402
from app.schemas.claims import ClaimRecord  # noqa: E402
from app.services import storage  # noqa: E402
from app.services.seed import read_claims  # noqa: E402

storage.get_storage = lambda: storage.LocalStorage(Path(_storage.name))


@pytest.fixture(scope="session")
def client():
    name = make_url(get_settings().sqlalchemy_url).database or ""
    if name and "test" not in name:
        pytest.exit(f"Refusing to clear database '{name}': its name does not contain 'test'.")
    Base.metadata.drop_all(get_engine())
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def session(client):
    with open_session() as database_session:
        yield database_session


@pytest.fixture(scope="session")
def sign_in(client):
    tokens: dict[str, str] = {}

    def headers(role: str) -> dict[str, str]:
        if role not in tokens:
            response = client.post(
                "/api/v1/auth/login",
                data={"username": f"{role}@example.test", "password": PASSWORD},
            )
            assert response.status_code == 200, response.text
            tokens[role] = response.json()["access_token"]
        return {"Authorization": f"Bearer {tokens[role]}"}

    return headers


@pytest.fixture(scope="session")
def claims() -> dict[str, ClaimRecord]:
    folder = get_settings().data_dir / "synthetic"
    records = read_claims(folder / "historical_claims.json")
    records += read_claims(folder / "new_claims.json")
    return {record.claim_id: record for record in records}
