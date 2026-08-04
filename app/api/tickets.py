import json
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.dependencies import get_cache, get_current_user, get_session
from app.models import User
from app.schemas import TicketAssign, TicketCreate, TicketRead, TicketUpdate
from app.service_areas import ServiceArea
from app.services.cache import Cache
from app.services.events import TicketEvent
from app.services.tickets import (
    assign_ticket,
    create_ticket,
    get_ticket,
    list_tickets,
    update_ticket,
)

router = APIRouter(tags=["Tickets"])
TICKET_LIST_CACHE_NAMESPACE = "ticket-list"


@router.get("/tickets", response_model=list[TicketRead])
async def ticket_queue(
    status_filter: Literal["open", "in_progress", "resolved"] | None = Query(
        default=None, alias="status"
    ),
    priority: Literal["low", "medium", "high"] | None = None,
    service_area: ServiceArea | None = None,
    search: str | None = Query(default=None, max_length=120),
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    cache: Cache = Depends(get_cache),
):
    cache_key = json.dumps(
        {
            "user_id": user.id,
            "role": user.role,
            "status": status_filter,
            "priority": priority,
            "service_area": service_area,
            "search": search,
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    cached = await cache.get(TICKET_LIST_CACHE_NAMESPACE, cache_key)
    if cached is not None:
        return cached

    tickets = list_tickets(
        session,
        user,
        status=status_filter,
        priority=priority,
        service_area=service_area,
        search=search,
    )
    payload = [TicketRead.model_validate(ticket).model_dump(mode="json") for ticket in tickets]
    await cache.set(TICKET_LIST_CACHE_NAMESPACE, cache_key, payload)
    return payload


@router.post("/tickets", response_model=TicketRead, status_code=status.HTTP_201_CREATED)
async def new_ticket(
    payload: TicketCreate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    cache: Cache = Depends(get_cache),
):
    ticket = create_ticket(session, user, **payload.model_dump())
    await cache.invalidate(TICKET_LIST_CACHE_NAMESPACE)
    return ticket


@router.get("/tickets/{ticket_id}", response_model=TicketRead)
def ticket_detail(
    ticket_id: int,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    return get_ticket(session, user, ticket_id)


@router.patch("/tickets/{ticket_id}", response_model=TicketRead)
async def edit_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    request: Request,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    cache: Cache = Depends(get_cache),
):
    ticket = update_ticket(session, user, ticket_id, **payload.model_dump())
    await cache.invalidate(TICKET_LIST_CACHE_NAMESPACE)
    await request.app.state.ticket_events.publish(
        TicketEvent.updated(ticket.id, ticket.status, user.email)
    )
    return ticket


@router.post("/tickets/{ticket_id}/assign", response_model=TicketRead)
async def set_assignee(
    ticket_id: int,
    payload: TicketAssign,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    cache: Cache = Depends(get_cache),
):
    ticket = assign_ticket(session, user, ticket_id, assignee_id=payload.assignee_id)
    await cache.invalidate(TICKET_LIST_CACHE_NAMESPACE)
    return ticket
