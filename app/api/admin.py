from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, get_session
from app.models import User
from app.schemas import UserCreate, UserPublic
from app.services.auth import create_user as create_demo_user

router = APIRouter(tags=["Administration"])


@router.post("/admin/users", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    return create_demo_user(
        session,
        current_user,
        email=payload.email,
        name=payload.name,
        role=payload.role,
        password=payload.password,
    )
