"""Sign-in limits and passwords."""

from datetime import timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import AuditEvent, User
from app.models.tables import utcnow

MAX_FAILURES = 10
BLOCK_TIME = timedelta(minutes=5)


def is_blocked(session: Session, email: str) -> bool:
    """Whether sign-in for this email failed too often in the last few minutes.

    Counted from the audit log, so every server sees the same number. Signing in, or a new
    password from an admin, starts the count again.
    """
    recent = AuditEvent.at > utcnow() - BLOCK_TIME
    own = and_(AuditEvent.actor == email, AuditEvent.action == "auth.login")
    cleared = select(func.max(AuditEvent.id)).where(
        recent,
        or_(
            and_(own, AuditEvent.allowed),
            and_(
                AuditEvent.resource == email,
                AuditEvent.action.in_(["user.create", "user.reset_password"]),
                AuditEvent.allowed,
            ),
        ),
    )
    failures = select(func.count(AuditEvent.id)).where(
        recent,
        own,
        AuditEvent.allowed.is_(False),
        AuditEvent.id > func.coalesce(cleared.scalar_subquery(), 0),
    )
    return session.scalar(failures) >= MAX_FAILURES


def end_sessions(user: User) -> None:
    """Sign the user out everywhere. The caller commits."""
    user.session_version += 1


def set_password(user: User, password: str, *, temporary: bool) -> None:
    """Change the password and end every session that used the old one. The caller commits."""
    user.password_hash = hash_password(password)
    user.must_change_password = temporary
    end_sessions(user)
