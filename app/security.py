import base64
import hashlib
import hmac
import json
import secrets
import time
from collections.abc import Mapping
from datetime import timedelta
from typing import Any


class AuthenticationError(ValueError):
    """Raised when credentials or signed tokens cannot be trusted."""


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(f"{value}{padding}")


def hash_password(password: str) -> str:
    """Hash a password with the standard-library scrypt implementation."""

    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    """Compare a password with a stored scrypt value without timing leaks."""

    try:
        algorithm, salt_hex, digest_hex = encoded.split("$", 2)
        if algorithm != "scrypt":
            return False
        actual = hashlib.scrypt(
            password.encode(),
            salt=bytes.fromhex(salt_hex),
            n=2**14,
            r=8,
            p=1,
            dklen=64,
        )
        return hmac.compare_digest(actual, bytes.fromhex(digest_hex))
    except (ValueError, TypeError):
        return False


def create_access_token(
    user_id: int,
    role: str,
    secret_key: str,
    *,
    expires_in: timedelta = timedelta(hours=8),
) -> str:
    """Create a compact signed bearer token for the demo application."""

    payload = {
        "sub": user_id,
        "role": role,
        "exp": int(time.time() + expires_in.total_seconds()),
    }
    body = _b64encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode())
    signature = hmac.new(secret_key.encode(), body.encode(), hashlib.sha256).digest()
    return f"{body}.{_b64encode(signature)}"


def read_access_token(token: str, secret_key: str) -> dict[str, Any]:
    """Validate a token and return the public identity claims."""

    try:
        body, encoded_signature = token.split(".", 1)
        supplied_signature = _b64decode(encoded_signature)
        expected_signature = hmac.new(secret_key.encode(), body.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(supplied_signature, expected_signature):
            raise AuthenticationError("invalid token signature")
        payload = json.loads(_b64decode(body))
    except AuthenticationError:
        raise
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        raise AuthenticationError("invalid token") from exc

    if not isinstance(payload, Mapping):
        raise AuthenticationError("invalid token claims")
    try:
        expires_at = int(payload["exp"])
        user_id = int(payload["sub"])
        role = payload["role"]
        if isinstance(payload["sub"], bool) or not isinstance(role, str) or not role:
            raise ValueError("invalid claim types")
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise AuthenticationError("invalid token claims") from exc
    if expires_at <= int(time.time()):
        raise AuthenticationError("expired token")
    return {"sub": user_id, "role": role}
