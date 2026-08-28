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
        (
            "I joined the Finance Operations team this week and cannot open the payroll "
            "portal after completing account activation."
        ),
        "open",
        "high",
        "identity_access",
        None,
        (
            (
                "customer",
                "ticket.created",
                (
                    "Submitted. Business impact: payroll setup is blocked before the "
                    "next Finance Operations review."
                ),
            ),
        ),
    ),
    (
        "VPN disconnects during calls",
        (
            "My Northstar remote connection drops whenever I join a video call from "
            "the regional planning workspace."
        ),
        "in_progress",
        "medium",
        "network_remote_work",
        "agent",
        (
            (
                "customer",
                "ticket.created",
                (
                    "Submitted. Business impact: I cannot reliably join the weekly "
                    "regional planning video calls."
                ),
            ),
            ("admin", "ticket.assigned", "Assigned to agent@qafusion.demo"),
            (
                "agent",
                "ticket.updated",
                (
                    "status:open->in_progress, work_note: reviewing the VPN client "
                    "and video-call diagnostics."
                ),
            ),
        ),
    ),
    (
        "Update distribution list",
        (
            "Please add the Workplace Services team to the weekly operations digest "
            "distribution list and its shared workspace."
        ),
        "resolved",
        "low",
        "collaboration_tools",
        "agent",
        (
            (
                "customer",
                "ticket.created",
                (
                    "Submitted. Business impact: Workplace Services is missing the "
                    "weekly operations digest and workspace updates."
                ),
            ),
            ("admin", "ticket.assigned", "Assigned to agent@qafusion.demo"),
            (
                "agent",
                "ticket.updated",
                (
                    "status:open->in_progress, work_note: confirming the distribution "
                    "list owner and workspace membership."
                ),
            ),
            (
                "agent",
                "ticket.updated",
                (
                    "status:in_progress->resolved, resolution: Workplace Services was "
                    "added to the digest and workspace access was confirmed."
                ),
            ),
        ),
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
        for (
            title,
            description,
            status,
            priority,
            service_area,
            assignee_role,
            activities,
        ) in DEMO_TICKETS:
            ticket = Ticket(
                title=title,
                description=description,
                status=status,
                priority=priority,
                service_area=service_area,
                customer_id=customer.id,
                assignee_id=users_by_role[assignee_role].id if assignee_role else None,
            )
            session.add(ticket)
            session.flush()
            for actor_role, action, detail in activities:
                session.add(
                    AuditEvent(
                        ticket_id=ticket.id,
                        actor_id=users_by_role[actor_role].id,
                        action=action,
                        detail=detail,
                    )
                )


def reset_demo_data(session: Session) -> None:
    """Replace only records owned by the known fictional demo identities."""

    with session.begin():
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

        seed_demo_data(session)
