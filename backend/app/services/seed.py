"""Loads the fictional demo data."""

import json
import logging
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.models import User
from app.schemas.auth import Role
from app.schemas.claims import ClaimRecord, Region
from app.services.claims import import_claims
from app.services.embeddings import Embedder

logger = logging.getLogger(__name__)

DEMO_USERS = [
    ("adjuster@example.test", "Demo Adjuster", Role.ADJUSTER, [Region.WEST, Region.CENTRAL]),
    ("supervisor@example.test", "Demo Supervisor", Role.SUPERVISOR, [Region.WEST, Region.CENTRAL]),
    ("admin@example.test", "Demo Admin", Role.ADMIN, []),
]


def read_claims(path: Path) -> list[ClaimRecord]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [ClaimRecord.model_validate(item) for item in data["claims"]]


def seed_claims(session: Session, data_dir: Path, embedder: Embedder) -> list[str]:
    folder = data_dir / "synthetic"
    added = []
    for name, kind in (("historical_claims", "historical"), ("new_claims", "new")):
        records = read_claims(folder / f"{name}.json")
        added += import_claims(session, records, kind, embedder, synthetic=True)
    return added


def seed_users(session: Session, settings: Settings) -> None:
    if settings.demo_user_password is None:
        logger.warning("DEMO_USER_PASSWORD is not set, so no demo users were created.")
        return
    password_hash = hash_password(settings.demo_user_password.get_secret_value())
    existing = set(session.scalars(select(User.email)))
    for email, full_name, role, regions in DEMO_USERS:
        if email not in existing:
            session.add(
                User(
                    email=email,
                    full_name=full_name,
                    role=role,
                    regions=[str(region) for region in regions],
                    password_hash=password_hash,
                )
            )
    session.commit()
