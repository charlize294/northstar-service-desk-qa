from datetime import timedelta

import pytest

from app.security import (
    AuthenticationError,
    create_access_token,
    hash_password,
    read_access_token,
    verify_password,
)


def test_password_round_trip():
    encoded = hash_password("Demo123!")

    assert encoded != "Demo123!"
    assert verify_password("Demo123!", encoded)
    assert not verify_password("wrong", encoded)


def test_signed_token_round_trip():
    token = create_access_token(7, "agent", "secret")

    assert read_access_token(token, "secret") == {"sub": 7, "role": "agent"}


def test_expired_token_is_rejected():
    token = create_access_token(7, "agent", "secret", expires_in=timedelta(seconds=-1))

    with pytest.raises(AuthenticationError, match="expired"):
        read_access_token(token, "secret")


def test_tampered_token_is_rejected():
    token = create_access_token(7, "agent", "secret")
    body, signature = token.split(".")
    changed_first_character = "A" if signature[0] != "A" else "B"
    tampered = f"{body}.{changed_first_character}{signature[1:]}"

    with pytest.raises(AuthenticationError, match="invalid"):
        read_access_token(tampered, "secret")
