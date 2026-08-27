from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BeforeValidator
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.templating import Jinja2Templates

from app.models import User
from app.security import AuthenticationError, create_access_token, read_access_token
from app.service_areas import SERVICE_AREA_DEFAULT, SERVICE_AREA_LABELS, ServiceArea
from app.services.auth import DuplicateUserError, authenticate, create_user, require_role
from app.services.events import TicketEvent
from app.services.ticket_presentation import activity_text, demo_target, iso_datetime
from app.services.tickets import (
    assign_ticket,
    create_ticket,
    get_ticket,
    list_ticket_activity,
    list_tickets,
    update_ticket,
)

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parent.parent / "templates")


def short_datetime(value: datetime) -> str:
    return value.strftime("%b %d, %Y · %H:%M")


templates.env.filters["short_datetime"] = short_datetime
templates.env.filters["iso_datetime"] = iso_datetime
templates.env.globals["service_area_labels"] = SERVICE_AREA_LABELS


def empty_to_none(value: object) -> object:
    return None if value == "" else value


type OptionalStatusFilter = Annotated[
    Literal["open", "in_progress", "resolved"] | None,
    BeforeValidator(empty_to_none),
]
type OptionalPriorityFilter = Annotated[
    Literal["low", "medium", "high"] | None,
    BeforeValidator(empty_to_none),
]
type OptionalServiceAreaFilter = Annotated[
    ServiceArea | None,
    BeforeValidator(empty_to_none),
]


def current_user(request: Request, session: Session) -> User | None:
    token = request.cookies.get("qafusion_session")
    if not token:
        return None
    try:
        claims = read_access_token(token, request.app.state.settings.secret_key)
    except AuthenticationError:
        return None
    user = session.get(User, claims["sub"])
    if user is None or user.role != claims["role"]:
        return None
    return user


def login_redirect() -> RedirectResponse:
    return RedirectResponse("/login", status_code=303)


def template_context(request: Request, user: User | None, **values):
    context = {"request": request, "user": user, **values}
    if user is not None:
        context["ws_token"] = create_access_token(
            user.id,
            user.role,
            request.app.state.settings.secret_key,
        )
    return context


@router.get("/", response_class=HTMLResponse)
def index(request: Request):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
    return RedirectResponse("/dashboard" if user else "/login", status_code=303)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(
        request,
        "login.html",
        template_context(request, None, error=None, page_title="Sign in"),
    )


@router.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    email: str = Form(),
    password: str = Form(),
):
    with request.app.state.session_factory() as session:
        try:
            user = authenticate(session, email, password)
        except AuthenticationError as exc:
            return templates.TemplateResponse(
                request,
                "login.html",
                template_context(
                    request,
                    None,
                    error=str(exc),
                    email=email,
                    page_title="Sign in",
                ),
                status_code=401,
            )
        token = create_access_token(
            user.id,
            user.role,
            request.app.state.settings.secret_key,
        )
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie(
        "qafusion_session",
        token,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        max_age=8 * 60 * 60,
    )
    return response


@router.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("qafusion_session")
    return response


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    status: OptionalStatusFilter = None,
    priority: OptionalPriorityFilter = None,
    service_area: OptionalServiceAreaFilter = None,
    search: str | None = None,
):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        all_tickets = list_tickets(session, user)
        filtered_tickets = list_tickets(
            session,
            user,
            status=status,
            priority=priority,
            service_area=service_area,
            search=search,
        )
        counts = {
            ticket_status: sum(ticket.status == ticket_status for ticket in all_tickets)
            for ticket_status in ("open", "in_progress", "resolved")
        }
        return templates.TemplateResponse(
            request,
            "dashboard.html",
            template_context(
                request,
                user,
                page_title="Service queue",
                tickets=filtered_tickets,
                counts=counts,
                filters={
                    "status": status or "",
                    "priority": priority or "",
                    "service_area": service_area or "",
                    "search": search or "",
                },
            ),
        )


@router.get("/tickets/new", response_class=HTMLResponse)
def new_ticket_page(
    request: Request,
    service_area: ServiceArea = SERVICE_AREA_DEFAULT,
):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        return templates.TemplateResponse(
            request,
            "ticket_form.html",
            template_context(
                request,
                user,
                page_title="Submit a request",
                service_areas=SERVICE_AREA_LABELS.items(),
                selected_service_area=service_area,
            ),
        )


@router.post("/tickets/new")
def new_ticket(
    request: Request,
    title: str = Form(min_length=3, max_length=160),
    description: str = Form(min_length=10, max_length=4000),
    priority: Literal["low", "medium", "high"] = Form(),
    service_area: ServiceArea = Form(default=SERVICE_AREA_DEFAULT),
):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        ticket = create_ticket(
            session,
            user,
            title=title,
            description=description,
            priority=priority,
            service_area=service_area,
        )
    return RedirectResponse(f"/tickets/{ticket.id}", status_code=303)


@router.get("/tickets/{ticket_id}", response_class=HTMLResponse)
def ticket_detail(request: Request, ticket_id: int):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        ticket = get_ticket(session, user, ticket_id)
        activity = list_ticket_activity(session, ticket.id)
        agents = list(
            session.scalars(select(User).where(User.role == "agent").order_by(User.name)).all()
        )
        return templates.TemplateResponse(
            request,
            "ticket_detail.html",
            template_context(
                request,
                user,
                page_title=ticket.title,
                ticket=ticket,
                agents=agents,
                demo_target=demo_target(ticket),
                timeline_entries=[
                    {"created_at": event.created_at, "text": activity_text(event)}
                    for event in activity
                ],
            ),
        )


@router.post("/tickets/{ticket_id}/update")
async def web_update_ticket(
    request: Request,
    ticket_id: int,
    status: Literal["open", "in_progress", "resolved"] = Form(),
    priority: Literal["low", "medium", "high"] = Form(),
):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        ticket = update_ticket(
            session,
            user,
            ticket_id,
            status=status,
            priority=priority,
        )
        await request.app.state.ticket_events.publish(
            TicketEvent.updated(ticket.id, ticket.status, user.email)
        )
    return RedirectResponse(f"/tickets/{ticket_id}?updated=1", status_code=303)


@router.post("/tickets/{ticket_id}/assign")
def web_assign_ticket(
    request: Request,
    ticket_id: int,
    assignee_id: int = Form(),
):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        assign_ticket(session, user, ticket_id, assignee_id=assignee_id)
    return RedirectResponse(f"/tickets/{ticket_id}?assigned=1", status_code=303)


@router.get("/admin/users", response_class=HTMLResponse)
def users_page(request: Request, created: int | None = None):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        require_role(user, "admin")
        users = list(session.scalars(select(User).order_by(User.role, User.name)).all())
        return templates.TemplateResponse(
            request,
            "admin_users.html",
            template_context(
                request,
                user,
                page_title="User management",
                users=users,
                created=bool(created),
            ),
        )


@router.post("/admin/users")
def web_create_user(
    request: Request,
    name: str = Form(min_length=2, max_length=120),
    email: str = Form(),
    role: Literal["customer", "agent", "admin"] = Form(),
    password: str = Form(min_length=8, max_length=128),
):
    with request.app.state.session_factory() as session:
        user = current_user(request, session)
        if user is None:
            return login_redirect()
        try:
            create_user(
                session,
                user,
                email=email,
                name=name,
                role=role,
                password=password,
            )
        except DuplicateUserError as exc:
            users = list(session.scalars(select(User).order_by(User.role, User.name)).all())
            return templates.TemplateResponse(
                request,
                "admin_users.html",
                template_context(
                    request,
                    user,
                    page_title="User management",
                    users=users,
                    created=False,
                    error=str(exc),
                    form_name=name,
                    form_email=email,
                    form_role=role,
                ),
                status_code=409,
            )
    return RedirectResponse("/admin/users?created=1", status_code=303)
