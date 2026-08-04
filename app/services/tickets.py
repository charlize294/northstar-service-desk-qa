from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import AuditEvent, Ticket, User
from app.service_areas import SERVICE_AREA_DEFAULT, ServiceArea
from app.services.auth import require_role


class TicketNotFoundError(LookupError):
    pass


class UserNotFoundError(LookupError):
    pass


def _ticket_query():
    return select(Ticket).options(
        selectinload(Ticket.customer),
        selectinload(Ticket.assignee),
    )


def list_tickets(
    session: Session,
    user: User,
    *,
    status: str | None = None,
    priority: str | None = None,
    service_area: ServiceArea | None = None,
    search: str | None = None,
) -> list[Ticket]:
    statement = _ticket_query().order_by(Ticket.updated_at.desc(), Ticket.id.desc())
    if user.role == "customer":
        statement = statement.where(Ticket.customer_id == user.id)
    if status:
        statement = statement.where(Ticket.status == status)
    if priority:
        statement = statement.where(Ticket.priority == priority)
    if service_area:
        statement = statement.where(Ticket.service_area == service_area)
    if search:
        term = f"%{search.strip()}%"
        statement = statement.where(
            or_(Ticket.title.ilike(term), Ticket.description.ilike(term))
        )
    return list(session.scalars(statement).all())


def get_ticket(session: Session, user: User, ticket_id: int) -> Ticket:
    ticket = session.scalar(_ticket_query().where(Ticket.id == ticket_id))
    if ticket is None:
        raise TicketNotFoundError("Ticket not found")
    if user.role == "customer" and ticket.customer_id != user.id:
        raise TicketNotFoundError("Ticket not found")
    return ticket


def list_ticket_activity(session: Session, ticket_id: int) -> list[AuditEvent]:
    statement = (
        select(AuditEvent)
        .options(selectinload(AuditEvent.actor))
        .where(AuditEvent.ticket_id == ticket_id)
        .order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc())
    )
    return list(session.scalars(statement).all())


def create_ticket(
    session: Session,
    user: User,
    *,
    title: str,
    description: str,
    priority: str,
    service_area: str = SERVICE_AREA_DEFAULT,
) -> Ticket:
    require_role(user, "customer", "admin")
    ticket = Ticket(
        title=title.strip(),
        description=description.strip(),
        priority=priority,
        service_area=service_area,
        status="open",
        customer_id=user.id,
    )
    session.add(ticket)
    session.flush()
    session.add(
        AuditEvent(
            ticket_id=ticket.id,
            actor_id=user.id,
            action="ticket.created",
            detail=f"Created with {priority} priority",
        )
    )
    session.commit()
    return get_ticket(session, user, ticket.id)


def update_ticket(
    session: Session,
    user: User,
    ticket_id: int,
    *,
    status: str | None,
    priority: str | None,
    service_area: str | None = None,
) -> Ticket:
    require_role(user, "agent", "admin")
    ticket = get_ticket(session, user, ticket_id)
    changes: list[str] = []
    if status is not None and status != ticket.status:
        changes.append(f"status:{ticket.status}->{status}")
        ticket.status = status
    if priority is not None and priority != ticket.priority:
        changes.append(f"priority:{ticket.priority}->{priority}")
        ticket.priority = priority
    if service_area is not None and service_area != ticket.service_area:
        changes.append(f"service_area:{ticket.service_area}->{service_area}")
        ticket.service_area = service_area
    if changes:
        session.add(
            AuditEvent(
                ticket_id=ticket.id,
                actor_id=user.id,
                action="ticket.updated",
                detail=", ".join(changes),
            )
        )
        session.commit()
    return get_ticket(session, user, ticket.id)


def assign_ticket(
    session: Session,
    user: User,
    ticket_id: int,
    *,
    assignee_id: int,
) -> Ticket:
    require_role(user, "admin")
    ticket = get_ticket(session, user, ticket_id)
    assignee = session.get(User, assignee_id)
    if assignee is None or assignee.role != "agent":
        raise UserNotFoundError("Agent not found")
    ticket.assignee = assignee
    session.add(
        AuditEvent(
            ticket_id=ticket.id,
            actor_id=user.id,
            action="ticket.assigned",
            detail=f"Assigned to {assignee.email}",
        )
    )
    session.commit()
    return get_ticket(session, user, ticket.id)
