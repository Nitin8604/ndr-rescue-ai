import pytest

from localization import localize_reply


@pytest.mark.parametrize(
    "language,expected",
    [
        ("en", "Your delivery has been rescheduled."),
        ("hi", "आपकी डिलीवरी का समय बदल दिया गया है।"),
        ("hinglish", "Aapki delivery reschedule kar di gayi hai."),
        ("ta", "உங்கள் டெலிவரி மறுதிட்டமிடப்பட்டது.")
    ]
)
def test_reschedule_response(language, expected):

    result = localize_reply(
        "Your delivery has been rescheduled.",
        language
    )

    assert result == expected


@pytest.mark.parametrize(
    "language,slot",
    [
        ("hi", "सुबह"),
        ("hinglish", "subah"),
        ("ta", "காலை")
    ]
)
def test_dynamic_confirmation(language, slot):

    reply = (
        "Confirm delivery on 2026-12-28 "
        "during the morning slot. Reply YES or NO."
    )

    result = localize_reply(reply, language)

    assert "2026-12-28" in result
    assert slot in result
    assert "YES" in result
    assert "NO" in result


@pytest.mark.parametrize(
    "language",
    ["hi", "hinglish", "ta"]
)
def test_prepaid_pending_response(language):

    reply = (
        "Your request to switch to prepaid "
        "has been recorded. Payment is pending."
    )

    result = localize_reply(reply, language)

    assert result != reply

    pending_words = {
        "hi": "बाकी",
        "hinglish": "pending",
        "ta": "நிலுவையில்"
    }

    assert pending_words[language] in result


def test_unknown_response_fallback():

    assert localize_reply(
        "Unknown response",
        "hi"
    ) == "Unknown response"


def test_empty_response():

    assert localize_reply("", "hi") == ""
