from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, verify_password
from app.models import User
from app.schemas.auth import PasswordChange, Token, UserProfile
from app.services.accounts import end_sessions, is_blocked, set_password
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: DbSession) -> Token:
    email = form.username.strip().lower()
    if is_blocked(session, email):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed attempts. Try again in 5 minutes."
        )
    user = session.get(User, email)
    valid = verify_password(form.password, user.password_hash if user else None)
    if user is None or not valid or not user.is_active:
        record_audit(session, email[:255], "auth.login", "session", allowed=False)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    record_audit(session, email, "auth.login", "session")
    token, expires_in = create_access_token(email, user.session_version)
    return Token(access_token=token, expires_in=expires_in)


@router.get("/me")
def read_profile(user: CurrentUser) -> UserProfile:
    return UserProfile.model_validate(user)


@router.post("/password")
def change_password(body: PasswordChange, user: CurrentUser, session: DbSession) -> Token:
    """Set a new password. Every other session ends, and this one continues on the new token."""
    if is_blocked(session, user.email):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed attempts. Try again in 5 minutes."
        )
    if not verify_password(body.current_password, user.password_hash):
        # Counted like a failed sign-in, so an open session cannot be used to guess it.
        record_audit(session, user.email, "auth.login", "password", allowed=False)
        raise HTTPException(status.HTTP_403_FORBIDDEN, "The current password is not correct.")
    if body.new_password == body.current_password:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Choose a password you have not used before."
        )
    set_password(user, body.new_password, temporary=False)
    record_audit(session, user.email, "auth.password", "account")
    token, expires_in = create_access_token(user.email, user.session_version)
    return Token(access_token=token, expires_in=expires_in)


@router.post("/sign-out-everywhere", status_code=status.HTTP_204_NO_CONTENT)
def sign_out_everywhere(user: CurrentUser, session: DbSession) -> None:
    """End every session of the signed-in user, including this one."""
    end_sessions(user)
    record_audit(session, user.email, "auth.sign_out_everywhere", "account")
