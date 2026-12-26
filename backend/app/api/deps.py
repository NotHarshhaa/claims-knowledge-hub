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

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DbSession = Annotated[Session, Depends(get_session)]


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: DbSession) -> User:
    email = read_access_token(token)
    # Loaded on every request, so a role change or deactivation applies at once.
    user = session.get(User, email) if email else None
    if user is None or not user.is_active:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Sign in again to continue.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def get_scope(user: CurrentUser) -> AccessScope:
    return AccessScope.for_user(user)


Scope = Annotated[AccessScope, Depends(get_scope)]


def not_found(session: Session, scope: AccessScope, action: str, resource: str) -> HTTPException:
    """Record the refusal and return a 404.

    A hidden record and a missing one give the same answer, so nobody can probe for
    restricted claims.
    """
    record_audit(session, scope.actor, action, resource, allowed=False)
    return HTTPException(status.HTTP_404_NOT_FOUND, "Not found, or you do not have access to it.")


def get_visible_claim(claim_id: str, session: DbSession, scope: Scope) -> Claim:
    claim = find_claim(session, claim_id, scope)
    if claim is None:
        raise not_found(session, scope, "claim.view", claim_id)
    return claim


VisibleClaim = Annotated[Claim, Depends(get_visible_claim)]
