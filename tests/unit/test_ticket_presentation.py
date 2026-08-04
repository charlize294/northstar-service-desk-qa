from datetime import UTC, datetime
from types import SimpleNamespace

from app.services.ticket_presentation import (
    DEMO_TARGET_HOURS,
    activity_text,
    demo_target,
    iso_datetime,
)


def test_demo_target_uses_priority_hours_from_ticket_created_time():
    ticket = SimpleNamespace(
        priority="high",
        created_at=datetime(2026, 8, 1, 8, 0, tzinfo=UTC),
    )

    assert DEMO_TARGET_HOURS == {"high": 4, "medium": 8, "low": 16}
    assert demo_target(ticket) == datetime(2026, 8, 1, 12, 0, tzinfo=UTC)


def test_iso_datetime_marks_persisted_naive_timestamps_as_utc():
    assert iso_datetime(datetime(2026, 8, 1, 8, 0)) == "2026-08-01T08:00:00+00:00"


def test_activity_text_describes_submission_with_the_persisted_actor():
    event = SimpleNamespace(
        action="ticket.created",
        detail="Created with high priority",
        actor=SimpleNamespace(name="Customer Demo", email="customer@qafusion.demo"),
    )

    assert activity_text(event) == "Customer Demo submitted the request."


def test_activity_text_describes_assignment_to_the_audited_target():
    event = SimpleNamespace(
        action="ticket.assigned",
        detail="Assigned to agent@qafusion.demo",
        actor=SimpleNamespace(name="Admin Demo", email="admin@qafusion.demo"),
    )

    assert activity_text(event) == "Admin Demo assigned the request to agent@qafusion.demo."


def test_activity_text_does_not_invent_an_assignment_target_from_unknown_detail():
    event = SimpleNamespace(
        action="ticket.assigned",
        detail="Assignment requested during triage",
        actor=SimpleNamespace(name="Admin Demo", email="admin@qafusion.demo"),
    )

    assert activity_text(event) == "Admin Demo assigned the request."


def test_activity_text_turns_ticket_change_conventions_into_plain_language():
    event = SimpleNamespace(
        action="ticket.updated",
        detail="status:open->in_progress, priority:medium->high",
        actor=SimpleNamespace(name="Agent Demo", email="agent@qafusion.demo"),
    )

    assert activity_text(event) == (
        "Agent Demo updated the request: status from Open to In progress; "
        "business impact from Medium to High."
    )


def test_activity_text_keeps_one_period_when_update_detail_already_ends_with_one():
    event = SimpleNamespace(
        action="ticket.updated",
        detail=(
            "status:open->in_progress, work_note: reviewing the VPN client "
            "and video-call diagnostics."
        ),
        actor=SimpleNamespace(name="Agent Demo", email="agent@qafusion.demo"),
    )

    assert activity_text(event) == (
        "Agent Demo updated the request: status from Open to In progress; "
        "work note: reviewing the VPN client and video-call diagnostics."
    )
