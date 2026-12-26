
from datetime import timedelta

import pytest

from schemas import AgentResponse

from state_machine import (
    ConversationContext,
    ConversationStateMachine
)

from validators import today_ist


def response(intent="unknown", **kwargs):

    return AgentResponse(
        language="en",
        intent=intent,
        reply="Test response",
        **kwargs
    )


def valid_date():

    day = today_ist()

    if day.weekday() == 6:
        day += timedelta(days=1)

    return day


@pytest.fixture
def machine():
    return ConversationStateMachine()


@pytest.fixture
def context():
    return ConversationContext()


def test_reschedule_confirmation(machine, context):

    result = machine.process(
        context,
        "Deliver morning",
        response(
            "reschedule",
            delivery_date=valid_date(),
            delivery_slot="morning"
        )
    )

    assert result.state == "awaiting_confirmation"
    assert result.action is None


def test_confirm_reschedule(machine, context):

    machine.process(
        context,
        "Deliver morning",
        response(
            "reschedule",
            delivery_date=valid_date(),
            delivery_slot="morning"
        )
    )

    result = machine.process(
        context,
        "YES",
        response("confirm")
    )

    assert result.action == "reattempt"
    assert result.state == "executing_action"
    assert result.payload["slot"] == "morning"


def test_missing_date(machine, context):

    result = machine.process(
        context,
        "Deliver morning",
        response(
            "reschedule",
            delivery_slot="morning"
        )
    )

    assert result.state == "collecting_details"
    assert result.action is None


def test_invalid_date(machine, context):

    result = machine.process(
        context,
        "Deliver yesterday",
        response(
            "reschedule",
            delivery_date=today_ist() - timedelta(days=1),
            delivery_slot="morning"
        )
    )

    assert result.action is None
    assert "past" in result.reply.lower()


def test_prepaid_confirmation(machine, context):

    result = machine.process(
        context,
        "Switch to prepaid",
        response("switch_prepaid")
    )

    assert result.state == "awaiting_confirmation"
    assert result.action is None

    result = machine.process(
        context,
        "YES",
        response("confirm")
    )

    assert result.action == "payment_mode"
    assert result.payload["mode"] == "prepaid"


def test_refusal_confirmation(machine, context):

    machine.process(
        context,
        "I do not want my parcel",
        response("refuse")
    )

    result = machine.process(
        context,
        "YES",
        response("confirm")
    )

    assert result.action == "rto"


def test_cancel_pending_action(machine, context):

    machine.process(
        context,
        "Switch to prepaid",
        response("switch_prepaid")
    )

    result = machine.process(
        context,
        "NO",
        response("cancel")
    )

    assert result.action is None
    assert context.pending_action is None


def test_stop_overrides_confirmation(machine, context):

    machine.process(
        context,
        "Switch to prepaid",
        response("switch_prepaid")
    )

    result = machine.process(
        context,
        "STOP",
        response("opt_out")
    )

    assert result.action == "opt_out"
    assert result.state == "opted_out"
    assert context.pending_action is None


def test_human_takeover(machine, context):

    result = machine.process(
        context,
        "I want a human agent",
        response("human_help")
    )

    assert result.state == "escalated"
    assert result.action is None


def test_address_confirmation(machine, context):

    machine.process(
        context,
        "Change address",
        response("update_address")
    )

    result = machine.submit_address(
        context,
        {
            "line1": "123 Test Street",
            "landmark": "Test School",
            "city": "Meerut",
            "pincode": "250001"
        }
    )

    assert result.state == "awaiting_confirmation"
    assert result.action is None

    result = machine.process(
        context,
        "YES",
        response("confirm")
    )

    assert result.action == "address"
    assert result.payload["pincode"] == "250001"


def test_no_implicit_confirmation(machine, context):

    machine.process(
        context,
        "Switch to prepaid",
        response("switch_prepaid")
    )

    result = machine.process(
        context,
        "Maybe later",
        response("confirm")
    )

    assert result.action is None
    assert result.state == "awaiting_confirmation"


def test_duplicate_confirmation(machine, context):

    machine.process(
        context,
        "Switch to prepaid",
        response("switch_prepaid")
    )

    machine.process(
        context,
        "YES",
        response("confirm")
    )

    result = machine.process(
        context,
        "YES",
        response("confirm")
    )

    assert result.action is None
