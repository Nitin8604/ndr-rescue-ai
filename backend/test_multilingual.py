import pytest

from datetime import timedelta

from multilingual import (
    detect_language,
    detect_local_intent
)

from schemas import Intent, DeliverySlot
from validators import today_ist


@pytest.mark.parametrize(
    "message,expected_language",
    [
        ("Please deliver tomorrow", "en"),
        ("kal subah delivery karo", "hinglish"),
        ("कल सुबह डिलीवरी करो", "hi"),
        ("நாளை காலை", "ta")
    ]
)
def test_language_detection(
    message,
    expected_language
):

    assert detect_language(
        message
    ) == expected_language


@pytest.mark.parametrize(
    "message",
    [
        "tomorrow morning",
        "kal subah delivery karo",
        "कल सुबह डिलीवरी करो",
        "நாளை காலை"
    ]
)
def test_multilingual_reschedule(message):

    result = detect_local_intent(message)

    assert result is not None

    assert result.intent == Intent.RESCHEDULE

    assert result.delivery_date == (
        today_ist() + timedelta(days=1)
    )

    assert result.delivery_slot == (
        DeliverySlot.MORNING
    )


@pytest.mark.parametrize(
    "message",
    [
        "address change karna hai",
        "पता बदलना है",
        "முகவரியை மாற்ற வேண்டும்"
    ]
)
def test_address_intent(message):

    result = detect_local_intent(message)

    assert result.intent == Intent.UPDATE_ADDRESS


@pytest.mark.parametrize(
    "message",
    [
        "prepaid karna hai",
        "प्रीपेड करना है",
        "ஆன்லைனில் பணம் செலுத்த வேண்டும்"
    ]
)
def test_prepaid_intent(message):

    result = detect_local_intent(message)

    assert result.intent == Intent.SWITCH_PREPAID


@pytest.mark.parametrize(
    "message",
    [
        "parcel nahi chahiye",
        "मुझे पार्सल नहीं चाहिए",
        "எனக்கு பார்சல் வேண்டாம்"
    ]
)
def test_refusal_intent(message):

    result = detect_local_intent(message)

    assert result.intent == Intent.REFUSE


def test_unknown_message():

    assert detect_local_intent(
        "random unknown message"
    ) is None


def test_negated_reschedule():

    assert detect_local_intent(
        "tomorrow morning is not possible"
    ) is None
