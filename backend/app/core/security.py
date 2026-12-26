"""Password hashing, access tokens and login throttling."""

import time
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from threading import Lock

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import get_settings

ALGORITHM = "HS256"
_hasher = PasswordHasher()
# Checked when an email is unknown, so both cases take about the same time.
_UNKNOWN_USER_HASH = _hasher.hash("no-such-user")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        _hasher.verify(password_hash or _UNKNOWN_USER_HASH, password)
    except (VerificationError, InvalidHashError):
        return False
    return password_hash is not None


def create_access_token(email: str) -> tuple[str, int]:
    settings = get_settings()
    lifetime = timedelta(minutes=settings.access_token_minutes)
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": email, "iat": now, "exp": now + lifetime},
        settings.jwt_secret.get_secret_value(),
        algorithm=ALGORITHM,
    )
    return token, int(lifetime.total_seconds())


def read_access_token(token: str) -> str | None:
    """Return the email in a valid token, or None."""
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret.get_secret_value(),
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        return None
    return payload["sub"]


class LoginThrottle:
    """Blocks an email after repeated failures. Held in memory, so it is per process."""

    def __init__(self, max_failures: int = 10, window_seconds: int = 300):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def _recent(self, email: str) -> list[float]:
        cutoff = time.monotonic() - self.window_seconds
        recent = [at for at in self._failures.get(email, []) if at > cutoff]
        if recent:
            self._failures[email] = recent
        else:
            self._failures.pop(email, None)
        return recent

    def is_blocked(self, email: str) -> bool:
        with self._lock:
            return len(self._recent(email)) >= self.max_failures

    def record_failure(self, email: str) -> None:
        with self._lock:
            self._recent(email)
            self._failures[email].append(time.monotonic())

    def reset(self, email: str) -> None:
        with self._lock:
            self._failures.pop(email, None)


login_throttle = LoginThrottle()
