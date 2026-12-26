import pytest

from safety import (
    mask_pii,
    is_opt_out,
    is_human_help,
    contains_restricted_offer
)

from prompts import (
    get_initial_message,
    INITIAL_MESSAGES
)


def test_phone_masking():
    result = mask_pii("Call me on 9876543210")
    assert "9876543210" not in result
    assert "[PHONE]" in result


def test_email_masking():
    result = mask_pii("Email test@example.com")
    assert "test@example.com" not in result
    assert "[EMAIL]" in result


def test_name_masking():
    result = mask_pii(
        "My name is Test Customer",
        ["Test Customer"]
    )
    assert "Test Customer" not in result


def test_address_masking():
    result = mask_pii(
        "Deliver to 123 Test Street",
        ["123 Test Street"]
    )
    assert "123 Test Street" not in result


def test_pincode_masking():
    result = mask_pii("Pincode is 250001")
    assert "250001" not in result


def test_stop_request():
    assert is_opt_out("STOP")


def test_hinglish_opt_out():
    assert is_opt_out("Please message mat karo")


def test_hindi_opt_out():
    assert is_opt_out("मैसेज मत करो")


def test_tamil_opt_out():
    assert is_opt_out("தொடர்பு கொள்ள வேண்டாம்")


def test_normal_message():
    assert not is_opt_out("Deliver tomorrow")


def test_human_help():
    assert is_human_help(
        "I want to talk to a person"
    )


def test_restricted_refund():
    assert contains_restricted_offer(
        "We will give you a refund"
    )


def test_restricted_discount():
    assert contains_restricted_offer(
        "You will receive a discount"
    )


def test_normal_reply():
    assert not contains_restricted_offer(
        "Please confirm your delivery date"
    )


@pytest.mark.parametrize(
    "language",
    ["en", "hi", "hinglish", "ta"]
)
def test_multilingual_messages(language):

    assert len(INITIAL_MESSAGES[language]) == 5

    message = get_initial_message(
        "CUSTOMER_NOT_REACHABLE",
        language
    )

    assert isinstance(message, str)
    assert len(message) > 0


def test_language_fallback():
    message = get_initial_message(
        "ADDRESS_ISSUE",
        "unsupported"
    )

    assert message == INITIAL_MESSAGES["en"][
        "ADDRESS_ISSUE"
    ]