from datetime import date, timedelta

import pytest

from pydantic import ValidationError

from validators import (
    validate_delivery_date,
    validate_delivery_slot,
    validate_pincode
)

from schemas import AgentResponse


TODAY = date(2026, 12, 24)


def test_valid_delivery_date():
    valid, _ = validate_delivery_date(
        TODAY + timedelta(days=1),
        TODAY
    )
    assert valid


def test_past_delivery_date():
    valid, _ = validate_delivery_date(
        TODAY - timedelta(days=1),
        TODAY
    )
    assert not valid


def test_date_beyond_three_days():
    valid, _ = validate_delivery_date(
        TODAY + timedelta(days=4),
        TODAY
    )
    assert not valid


def test_sunday_delivery():
    valid, _ = validate_delivery_date(
        date(2026, 12, 27),
        TODAY
    )
    assert not valid


def test_valid_slot():
    valid, _ = validate_delivery_slot("morning")
    assert valid


def test_invalid_slot():
    valid, _ = validate_delivery_slot("midnight")
    assert not valid


def test_valid_pincode():
    valid, _ = validate_pincode("250001")
    assert valid


def test_invalid_pincode():
    valid, _ = validate_pincode("12345")
    assert not valid


def test_valid_agent_response():
    result = AgentResponse(
        language="hinglish",
        intent="reschedule",
        reply="Aap kis time delivery chahte hain?"
    )

    assert result.intent.value == "reschedule"


def test_invalid_agent_language():
    with pytest.raises(ValidationError):
        AgentResponse(
            language="unknown",
            intent="reschedule",
            reply="Select delivery time."
        )