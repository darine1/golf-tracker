"""
Password hashing for email/password accounts (AUTH-1, AUTH-2, SEC-4).

Argon2id via argon2-cffi. The stored hash string carries the algorithm,
its settings and the salt, so the password_hash column is all we need.
The token helpers (JWT + refresh tokens) will be added to this file next.
"""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# One shared hasher with the library's defaults (Argon2id, RFC 9106 settings:
# 64 MiB memory, 3 passes). Slow on purpose, so each guess costs an attacker.
_ph = PasswordHasher()

# A hash of a throwaway string, computed once when the module loads.
# When login can't find the email, it still verifies the typed password
# against this, so "no such user" takes as long as "wrong password" and
# response times don't reveal which emails have accounts (SEC-4).
# It can't be used to log in: no user row ever stores it.
DUMMY_PASSWORD_HASH = _ph.hash("timing-equalizer-not-a-real-password")


def hash_password(password: str) -> str:
    """Return the Argon2id hash to store in users.password_hash."""
    # Each call makes a new random salt, so the same password gives a
    # different string every time. Store the whole string as-is.
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """True if password matches password_hash, otherwise False. Never raises."""
    try:
        # Note the order: hash first, then password. verify() returns True
        # on a match; on a mismatch it raises instead of returning False.
        return _ph.verify(password_hash, password)
    except VerificationError:
        # Wrong password. VerifyMismatchError is a subclass of this, so this
        # also covers any other "didn't verify" case the library adds later.
        return False
    except InvalidHashError:
        # The stored value isn't an Argon2 hash at all (corrupt data).
        # Treat it as a failed login rather than crashing with a 500, so
        # every failure looks identical from outside (SEC-4).
        return False


def needs_rehash(password_hash: str) -> bool:
    """True if the hash was made with older settings and should be redone.

    Login calls this after a successful verify: if True, it re-hashes the
    password the user just typed and saves the new hash. That way, raising
    the cost later upgrades everyone silently as they log in.
    """
    # Compares the settings inside the stored string with _ph's current ones.
    return _ph.check_needs_rehash(password_hash)

# --- Tokens (AUTH-6, SEC-7) ---

# HMAC-SHA256 signed with settings.jwt_secret. Only the API signs and
# checks tokens, so one shared secret (symmetric) is all we need.
JWT_ALGORITHM = "HS256"


def create_access_token(user_id: uuid.UUID) -> str:
    """Signed JWT that proves who the caller is for access_token_minutes."""
    # Timezone-aware UTC. datetime.utcnow() is deprecated and gives a
    # naive datetime, which is easy to get wrong when comparing times.
    now = datetime.now(timezone.utc)
    payload = {
        # "sub" (subject) = whose token this is. The JWT spec says it must
        # be a string, so the UUID is converted.
        "sub": str(user_id),
        # Issued-at and expiry. PyJWT turns datetimes into Unix timestamps
        # and checks "exp" for us on decode.
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    # The payload is only base64-encoded, not encrypted: anyone can read it.
    # The signature just stops anyone from changing it. Never put secrets here.
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> uuid.UUID | None:
    """User id from a valid, unexpired access token; None for anything else."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            # Always pin the allowed algorithms. Leaving this open lets an
            # attacker choose the algorithm themselves ("alg confusion").
            algorithms=[JWT_ALGORITHM],
            # Reject tokens missing any of these, even if correctly signed.
            options={"require": ["exp", "iat", "sub"]},
        )
        return uuid.UUID(payload["sub"])
    except jwt.InvalidTokenError:
        # Base class for every PyJWT failure: bad signature, expired
        # (ExpiredSignatureError), missing claim, malformed token.
        return None
    except ValueError:
        # "sub" was signed by us but isn't a valid UUID string. Shouldn't
        # happen, but a bad token must never crash the request.
        return None


def new_refresh_token() -> str:
    """A fresh random refresh token. Sent to the app once, never stored."""
    # 32 bytes = 256 bits from the OS's cryptographic generator. The
    # random module is predictable and must never be used for tokens.
    # token_urlsafe gives about 43 characters that are safe in JSON and URLs.
    return secrets.token_urlsafe(32)


def hash_refresh_token(token: str) -> str:
    """SHA-256 hex digest stored in refresh_tokens.token_hash (64 chars)."""
    # Plain SHA-256, not Argon2: the token is already 256 random bits, so
    # it can't be guessed and doesn't need a slow hash. It also needs to
    # give the same output every time (no salt), so /refresh can look the
    # token up by its hash.
    return hashlib.sha256(token.encode()).hexdigest()