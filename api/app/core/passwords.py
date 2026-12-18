"""
Common-password check for sign-up (AUTH-1).

Loads the UK NCSC's top-100k breached passwords once at startup into a
frozenset, so each check is a single fast lookup.
"""
from pathlib import Path

# app/core/passwords.py -> app/data/common_passwords.txt
_LIST_PATH = Path(__file__).resolve().parent.parent / "data" / "common_passwords.txt"


def _load() -> frozenset[str]:
    with _LIST_PATH.open(encoding="utf-8") as f:
        # Keep only 8+ characters: shorter ones already fail the minimum
        # length, so storing them would just waste memory. Lowercased so
        # "Password123" is caught as well as "password123".
        return frozenset(
            word for line in f if len(word := line.strip().lower()) >= 8
        )


# Built once when the module is first imported, not on every request.
COMMON_PASSWORDS = _load()


def is_common_password(password: str) -> bool:
    """True if the password (ignoring case) is on the common list."""
    return password.lower() in COMMON_PASSWORDS