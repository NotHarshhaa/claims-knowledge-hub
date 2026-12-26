"""Accounts. Only admins can use these."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import DbSession, Scope, require_right
from app.core.access import AccessScope
from app.core.security import generate_password
from app.models import User
from app.schemas.auth import NewPassword, UserCreate, UserDetail, UserEdit
from app.services.accounts import end_sessions, set_password
from app.services.audit import record_audit

router = APIRouter(prefix="/users", tags=["users"])


def _find(session: DbSession, scope: AccessScope, email: str, action: str) -> User:
    require_right(session, scope, scope.can_administer, action, email[:255])
    user = session.get(User, email.strip().lower())
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "There is no account with this email.")
    return user


@router.get("")
def list_users(session: DbSession, scope: Scope) -> list[UserDetail]:
    require_right(session, scope, scope.can_administer, "user.list", "users")
    users = session.scalars(select(User).order_by(User.is_active.desc(), User.full_name))
    return [UserDetail.model_validate(user) for user in users]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, session: DbSession, scope: Scope) -> NewPassword:
    """Create an account with a temporary password, which is only shown in this answer."""
    require_right(session, scope, scope.can_administer, "user.create", body.email)
    if session.get(User, body.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "There is already an account for this email.")
    password = generate_password()
    user = User(**body.model_dump(mode="json"), session_version=0)
    set_password(user, password, temporary=True)
    session.add(user)
    record_audit(session, scope.actor, "user.create", user.email, role=user.role)
    return NewPassword(user=UserDetail.model_validate(user), temporary_password=password)


@router.put("/{email}")
def update_user(email: str, body: UserEdit, session: DbSession, scope: Scope) -> UserDetail:
    user = _find(session, scope, email, "user.edit")
    if user.email == scope.actor and (body.role != user.role or not body.is_active):
        # This also means there is always at least one active admin.
        raise HTTPException(
            status.HTTP_409_CONFLICT, "You cannot change your own role or turn off your account."
        )
    values = body.model_dump(mode="json")
    changed = [name for name, value in values.items() if getattr(user, name) != value]
    for name in changed:
        setattr(user, name, values[name])
    if "is_active" in changed:
        end_sessions(user)
    if changed:
        record_audit(session, scope.actor, "user.edit", user.email, fields=changed)
    return UserDetail.model_validate(user)


@router.post("/{email}/reset-password")
def reset_password(email: str, session: DbSession, scope: Scope) -> NewPassword:
    """Replace the password with a temporary one and end the user's sessions."""
    user = _find(session, scope, email, "user.reset_password")
    if user.email == scope.actor:
        raise HTTPException(status.HTTP_409_CONFLICT, "Change your own password on your account.")
    password = generate_password()
    set_password(user, password, temporary=True)
    record_audit(session, scope.actor, "user.reset_password", user.email)
    return NewPassword(user=UserDetail.model_validate(user), temporary_password=password)
