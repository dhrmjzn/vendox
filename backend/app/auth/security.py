"""Credentials and tokens.

Passwords are hashed with PBKDF2-HMAC-SHA256 from the standard library rather
than pulling in bcrypt: it is a sound choice at this iteration count and keeps
the dependency list honest.

Tokens are signed JWTs verified on every request. Signature verification is
never disabled, including in development - a decode that skips it is the most
common way an auth layer turns out to be decorative.

When Supabase Auth is adopted, only :func:`decode_token` changes: it verifies
against the project JWKS instead of the shared secret. Everything downstream
consumes a Principal and is unaffected.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.config import settings

_PBKDF2_ROUNDS = 200_000
_TOKEN_TTL = timedelta(hours=12)

ROLE_COMMITTEE = "committee"
ROLE_VENDOR = "vendor"


@dataclass(frozen=True)
class Principal:
    """The authenticated caller, as proven by a verified token."""

    profile_id: str
    role: str
    full_name: str
    vendor_id: str | None = None

    @property
    def is_committee(self) -> bool:
        return self.role == ROLE_COMMITTEE

    @property
    def is_vendor(self) -> bool:
        return self.role == ROLE_VENDOR


# --------------------------------------------------------------------------
# passwords
# --------------------------------------------------------------------------


def hash_password(password: str, *, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ROUNDS
    )
    return f"pbkdf2_sha256${_PBKDF2_ROUNDS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    """Constant-time check that tolerates malformed or absent hashes."""
    if not stored:
        return False
    try:
        algorithm, rounds, salt, expected = stored.split("$")
    except ValueError:
        return False
    if algorithm != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(rounds)
    )
    return hmac.compare_digest(digest.hex(), expected)


# --------------------------------------------------------------------------
# tokens
# --------------------------------------------------------------------------


def create_access_token(principal: Principal) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "sub": principal.profile_id,
        "role": principal.role,
        "name": principal.full_name,
        "iat": int(now.timestamp()),
        "exp": int((now + _TOKEN_TTL).timestamp()),
    }
    if principal.vendor_id:
        claims["vendor_id"] = principal.vendor_id
    return jwt.encode(claims, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


class InvalidToken(Exception):
    """Raised for a missing, malformed, tampered or expired token."""


def decode_token(token: str) -> Principal:
    try:
        claims = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
    except JWTError as exc:
        raise InvalidToken(str(exc)) from exc

    profile_id = claims.get("sub")
    role = claims.get("role")
    if not profile_id or role not in (ROLE_COMMITTEE, ROLE_VENDOR):
        raise InvalidToken("token is missing a usable subject or role")

    return Principal(
        profile_id=profile_id,
        role=role,
        full_name=claims.get("name", ""),
        vendor_id=claims.get("vendor_id"),
    )


def token_ttl_seconds() -> int:
    return int(_TOKEN_TTL.total_seconds())
