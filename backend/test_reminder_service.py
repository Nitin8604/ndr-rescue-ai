from datetime import datetime, timezone, timedelta
from types import SimpleNamespace

import pytest

from reminder_service import (
    ReminderService,
    REMINDER_MESSAGES
)


@pytest.fixture
def records():

    now = datetime.now(timezone.utc)

    conversation = SimpleNamespace(
        status="active",
        state="started",
        reminder_count=0,
        human_takeover=False,
        contacted_at=None,
        created_at=now - timedelta(minutes=31)
    )

    shipment = SimpleNamespace(
        opted_out=False
    )

    return conversation, shipment, now


def test_eligible_reminder(records):

    c, s, now = records

    assert ReminderService.is_eligible(c, s, now)


def test_too_early(records):

    c, s, now = records

    c.created_at = now - timedelta(minutes=10)

    assert not ReminderService.is_eligible(c, s, now)


def test_duplicate_reminder(records):

    c, s, now = records

    c.reminder_count = 1

    assert not ReminderService.is_eligible(c, s, now)


def test_opted_out(records):

    c, s, now = records

    s.opted_out = True

    assert not ReminderService.is_eligible(c, s, now)


def test_human_takeover(records):

    c, s, now = records

    c.human_takeover = True

    assert not ReminderService.is_eligible(c, s, now)


def test_customer_already_replied(records):

    c, s, now = records

    c.contacted_at = now

    assert not ReminderService.is_eligible(c, s, now)


def test_resolved_conversation(records):

    c, s, now = records

    c.status = "resolved"

    assert not ReminderService.is_eligible(c, s, now)


def test_confirmation_pending(records):

    c, s, now = records

    c.state = "awaiting_confirmation"

    assert not ReminderService.is_eligible(c, s, now)


def test_missing_creation_time(records):

    c, s, now = records

    c.created_at = None

    assert not ReminderService.is_eligible(c, s, now)


def test_exact_reminder_boundary(records):

    c, s, now = records

    c.created_at = now - timedelta(minutes=30)

    assert ReminderService.is_eligible(c, s, now)


@pytest.mark.parametrize(
    "language",
    ["en", "hinglish", "hi", "ta"]
)
def test_localized_reminder(language):

    assert language in REMINDER_MESSAGES

    assert "STOP" in REMINDER_MESSAGES[language]

    assert len(REMINDER_MESSAGES[language]) > 0
