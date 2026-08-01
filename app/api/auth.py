from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.dependencies import get_session
from app.schemas import TokenRequest, TokenResponse, UserPublic
from app.security import create_access_token
from app.services.auth import authenticate

router = APIRouter(tags=["Authentication"])


@router.post("/auth/token", response_model=TokenResponse)
def issue_token(
    payload: TokenRequest,
    request: Request,
    session: Session = Depends(get_session),
) -> TokenResponse:
    user = authenticate(session, payload.email, payload.password)
    token = create_access_token(
        user.id,
        user.role,
        request.app.state.settings.secret_key,
    )
    return TokenResponse(access_token=token, user=UserPublic.model_validate(user))

