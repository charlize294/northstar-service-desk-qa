from collections.abc import Generator

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.models import User
from app.security import AuthenticationError, read_access_token
from app.services.cache import Cache

bearer_scheme = HTTPBearer(auto_error=False)


def get_session(request: Request) -> Generator[Session, None, None]:
    with request.app.state.session_factory() as session:
        yield session


def get_cache(request: Request) -> Cache:
    return request.app.state.cache


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_session),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        claims = read_access_token(credentials.credentials, request.app.state.settings.secret_key)
    except AuthenticationError as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from exc
    user = session.get(User, claims["sub"])
    if user is None or user.role != claims["role"]:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user
