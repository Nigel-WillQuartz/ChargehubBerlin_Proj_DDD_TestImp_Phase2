from __future__ import annotations

import hashlib


def hash_password(password: str, salt: str, *, iterations: int = 120_000) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256.

    - `salt` is expected to be a hex string.
    - We return a hex digest to store in SQLite.
    """
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string")
    if not isinstance(salt, str) or not salt:
        raise ValueError("Salt must be a non-empty string")

    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    return dk.hex()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """Verify a password against a stored hash."""
    return hash_password(password, salt) == expected_hash
