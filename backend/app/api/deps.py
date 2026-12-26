"""Shared request dependencies."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.access import AccessScope
from app.core.database import get_session
from app.core.security import read_access_token
from app.models import Claim, User
from app.services.audit import record_audit
from app.services.claims import find_claim

PASSWORD_CHANGE_HEADER = "X-Password-Change"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DbSession = Annotated[Session, Depends(get_session)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: DbSession) -> User:
    email, session_version = read_access_token(token) or ("", 0)
    # Loaded on every request, so a role change or deactivation applies at once.
    user = session.get(User, email) if email else None
    if user is None or not user.is_active or user.session_version != session_version:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Sign in again to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_scope(user: CurrentUser) -> AccessScope:
    if user.must_change_password:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Choose your own password before you continue.",
            headers={PASSWORD_CHANGE_HEADER: "required"},
        )
    return AccessScope.for_user(user)


Scope = Annotated[AccessScope, Depends(get_scope)]


def not_found(session: Session, scope: AccessScope, action: str, resource: str) -> HTTPException:
    """Record the refusal and return a 404.

    A hidden record and a missing one give the same answer, so nobody can probe for
    restricted claims.
    """
    record_audit(session, scope.actor, action, resource, allowed=False)
    return HTTPException(status.HTTP_404_NOT_FOUND, "Not found, or you do not have access to it.")


def require_right(
    session: Session, scope: AccessScope, allowed: bool, action: str, resource: str
) -> None:
    """Record the refusal and return a 403 when the user's role does not allow this."""
    if allowed:
        return
    record_audit(session, scope.actor, action, resource, allowed=False)
    raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role does not allow this.")


def get_visible_claim(claim_id: str, session: DbSession, scope: Scope) -> Claim:
    claim = find_claim(session, claim_id, scope)
    if claim is None:
        raise not_found(session, scope, "claim.view", claim_id)
    return claim


VisibleClaim = Annotated[Claim, Depends(get_visible_claim)]
