from datetime import UTC, datetime, timedelta

from app.models import AuditEvent, Ticket

DEMO_TARGET_HOURS = {"high": 4, "medium": 8, "low": 16}


def demo_target(ticket: Ticket) -> datetime:
    """Return the deterministic demo response target for a ticket."""

    return ticket.created_at + timedelta(hours=DEMO_TARGET_HOURS[ticket.priority])


def iso_datetime(value: datetime) -> str:
    """Serialize persisted UTC timestamps for semantic HTML time elements."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat()


def activity_text(event: AuditEvent) -> str:
    """Convert one persisted audit event into concise, human-readable activity text."""

    actor = event.actor
    actor_name = actor.name if actor is not None and actor.name else "A team member"

    if event.action == "ticket.created":
        return f"{actor_name} submitted the request."
    if event.action == "ticket.assigned":
        assignment_prefix = "Assigned to "
        if event.detail.startswith(assignment_prefix):
            target = event.detail.removeprefix(assignment_prefix).strip()
        else:
            target = ""
        if target:
            return f"{actor_name} assigned the request to {target}."
        return f"{actor_name} assigned the request."
    if event.action == "ticket.updated":
        changes = [_readable_change(change) for change in event.detail.split(",") if change.strip()]
        if changes:
            activity = f"{actor_name} updated the request: {'; '.join(changes)}"
            if activity.endswith((".", "!", "?")):
                return activity
            return f"{activity}."
        return f"{actor_name} updated the request."

    detail = event.detail.strip()
    if detail:
        return f"{actor_name}: {detail}"
    return f"{actor_name} recorded {event.action.replace('.', ' ')}."


def _readable_change(change: str) -> str:
    field, separator, value = change.strip().partition(":")
    if not separator:
        return change.strip()

    previous, arrow, current = value.partition("->")
    label = {"priority": "business impact", "service_area": "service area"}.get(
        field, field.replace("_", " ")
    )
    if arrow:
        return f"{label} from {_display_value(previous)} to {_display_value(current)}"
    return f"{label}: {value.strip()}"


def _display_value(value: str) -> str:
    return value.strip().replace("_", " ").capitalize()
