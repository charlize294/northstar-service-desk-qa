from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.service_areas import SERVICE_AREA_DEFAULT, ServiceArea


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    name: str
    role: Literal["customer", "agent", "admin"]


class TokenRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserPublic


class TicketCreate(BaseModel):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=10, max_length=4000)
    priority: Literal["low", "medium", "high"] = "medium"
    service_area: ServiceArea = SERVICE_AREA_DEFAULT


class TicketUpdate(BaseModel):
    status: Literal["open", "in_progress", "resolved"] | None = None
    priority: Literal["low", "medium", "high"] | None = None
    service_area: ServiceArea | None = None


class TicketAssign(BaseModel):
    assignee_id: int = Field(gt=0)


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: Literal["open", "in_progress", "resolved"]
    priority: Literal["low", "medium", "high"]
    service_area: ServiceArea
    customer: UserPublic
    assignee: UserPublic | None = None
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=2, max_length=120)
    role: Literal["customer", "agent", "admin"]
    password: str = Field(min_length=8, max_length=128)


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: str
    environment: str
