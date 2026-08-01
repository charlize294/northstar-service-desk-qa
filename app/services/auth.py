from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User
from app.security import AuthenticationError, hash_password, verify_password


class AuthorizationError(PermissionError):
    """Raised when a valid user lacks the role for an operation."""


def authenticate(session: Session, email: str, password: str) -> User:
    """Return the user matching valid credentials without revealing which field failed."""

    normalized_email = email.strip().lower()
    user = session.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(password, user.password_hash):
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
        return existing
    user = User(
        email=normalized_email,
        name=name.strip(),
        role=role,
        password_hash=hash_password(password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
