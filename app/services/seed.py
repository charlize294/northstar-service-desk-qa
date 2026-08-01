from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session

from app.models import AuditEvent, Ticket, User
from app.security import hash_password

DEMO_PASSWORD = "Demo123!"
DEMO_USERS = (
    ("admin@qafusion.demo", "Admin Demo", "admin"),
    ("agent@qafusion.demo", "Agent Demo", "agent"),
    ("customer@qafusion.demo", "Customer Demo", "customer"),
)
DEMO_EMAILS = tuple(user[0] for user in DEMO_USERS)

DEMO_TICKETS = (
    (
        "Payroll portal access",
        "New starter cannot open the payroll portal after account activation.",
        "open",
        "high",
    ),
    (
        "VPN disconnects during calls",
        "Remote connection drops whenever the video meeting client starts.",
        "in_progress",
        "medium",
    ),
    (
        "Update distribution list",
        "Add the Customer Success team to the weekly operations digest.",
        "resolved",
        "low",
    ),
)


def seed_demo_data(session: Session) -> None:
    """Create stable fictional users and representative tickets exactly once."""

    users_by_role: dict[str, User] = {}
    for email, name, role in DEMO_USERS:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(
                email=email,
                name=name,
                role=role,
                password_hash=hash_password(DEMO_PASSWORD),
            )
            session.add(user)
        users_by_role[role] = user
    session.flush()

    customer = users_by_role["customer"]
    demo_ticket_count = session.scalar(
        select(func.count(Ticket.id)).where(Ticket.customer_id == customer.id)
    )
    if demo_ticket_count == 0:
        agent = users_by_role["agent"]
        for title, description, status, priority in DEMO_TICKETS:
            session.add(
                Ticket(
                    title=title,
                    description=description,
                    status=status,
                    priority=priority,
                    customer_id=customer.id,
                    assignee_id=agent.id if status != "open" else None,
                )
            )
    session.commit()


def reset_demo_data(session: Session) -> None:
    """Replace only records owned by the known fictional demo identities."""

    demo_user_ids = list(
        session.scalars(select(User.id).where(User.email.in_(DEMO_EMAILS))).all()
    )
    if demo_user_ids:
        demo_ticket_ids = list(
            session.scalars(
                select(Ticket.id).where(Ticket.customer_id.in_(demo_user_ids))
            ).all()
        )
        audit_scope = AuditEvent.actor_id.in_(demo_user_ids)
        if demo_ticket_ids:
            audit_scope = or_(
                audit_scope,
                AuditEvent.ticket_id.in_(demo_ticket_ids),
            )
        session.execute(delete(AuditEvent).where(audit_scope))
        if demo_ticket_ids:
            session.execute(delete(Ticket).where(Ticket.id.in_(demo_ticket_ids)))
        session.execute(
            update(Ticket)
            .where(Ticket.assignee_id.in_(demo_user_ids))
            .values(assignee_id=None)
        )
        session.execute(delete(User).where(User.id.in_(demo_user_ids)))
        session.commit()

    seed_demo_data(session)
