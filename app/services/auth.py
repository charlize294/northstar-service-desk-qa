from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.security import AuthenticationError, hash_password, verify_password

_DUMMY_PASSWORD_HASH = (
    "scrypt$00112233445566778899aabbccddeeff$"
    "2130ce473762dcaa8676b24ae8ef2b9e4b8382c2b1f49d8d6ff6dd8392d381e581bb891366fa807d7dde50fa582f6c99d44c29b63ecf5087e59e0b51be7d2943"
)


class AuthorizationError(PermissionError):
    """Raised when a valid user lacks the role for an operation."""


class DuplicateUserError(ValueError):
    """Raised when an account already exists for a normalized email."""


def authenticate(session: Session, email: str, password: str) -> User:
    """Return the user matching valid credentials without revealing which field failed."""

    normalized_email = email.strip().lower()
    user = session.scalar(select(User).where(User.email == normalized_email))
    password_hash = user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
    password_valid = verify_password(password, password_hash)
    if user is None or not password_valid:
        raise AuthenticationError("Invalid email or password")
    return user


def require_role(user: User, *allowed_roles: str) -> User:
    """Return a permitted user or raise a stable role-specific error."""

    if user.role in allowed_roles:
        return user
    if allowed_roles == ("admin",):
        raise AuthorizationError("Administrator role required")
    readable = " or ".join(role.replace("_", " ").title() for role in allowed_roles)
    raise AuthorizationError(f"{readable} role required")


def create_user(
    session: Session,
    current_user: User,
    *,
    email: str,
    name: str,
    role: str,
    password: str,
) -> User:
    require_role(current_user, "admin")
    normalized_email = email.strip().lower()
    existing = session.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise DuplicateUserError("A user with that email already exists")
    user = User(
        email=normalized_email,
        name=name.strip(),
        role=role,
        password_hash=hash_password(password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        duplicate = session.scalar(select(User.id).where(User.email == normalized_email))
        if duplicate is not None:
            raise DuplicateUserError("A user with that email already exists") from None
        raise
    session.refresh(user)
    return user
