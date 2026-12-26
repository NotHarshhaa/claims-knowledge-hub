from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import CurrentUser, DbSession
from app.core.security import create_access_token, login_throttle, verify_password
from app.models import User
from app.schemas.auth import Token, UserProfile
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: DbSession) -> Token:
    email = form.username.strip().lower()
    if login_throttle.is_blocked(email):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many failed attempts. Try again in 5 minutes."
        )
    user = session.get(User, email)
    valid = verify_password(form.password, user.password_hash if user else None)
    if user is None or not valid or not user.is_active:
        login_throttle.record_failure(email)
        record_audit(session, email[:255], "auth.login", "session", allowed=False)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password.")
    login_throttle.reset(email)
    record_audit(session, email, "auth.login", "session")
    token, expires_in = create_access_token(email)
    return Token(access_token=token, expires_in=expires_in)


@router.get("/me")
def read_profile(user: CurrentUser) -> UserProfile:
    return UserProfile.model_validate(user)
