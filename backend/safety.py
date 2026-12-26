import re
import unicodedata


EMAIL_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)

PHONE_PATTERN = re.compile(
    r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)"
)

LONG_NUMBER_PATTERN = re.compile(
    r"(?<!\d)\d{8,}(?!\d)"
)

PINCODE_PATTERN = re.compile(
    r"(?<!\d)[1-9]\d{5}(?!\d)"
)


def normalize_text(text: str) -> str:
    return unicodedata.normalize(
        "NFKC", text
    ).strip().casefold()


def mask_pii(
    text: str,
    known_values: list[str] | None = None
) -> str:

    result = text

    for value in sorted(
        known_values or [],
        key=len,
        reverse=True
    ):
        if value and value.strip():
            result = re.sub(
                re.escape(value),
                "[REDACTED]",
                result,
                flags=re.IGNORECASE
            )

    result = EMAIL_PATTERN.sub(
        "[EMAIL]", result
    )

    result = PHONE_PATTERN.sub(
        "[PHONE]", result
    )

    result = LONG_NUMBER_PATTERN.sub(
        "[NUMBER]", result
    )

    result = PINCODE_PATTERN.sub(
        "[PINCODE]", result
    )

    return result


def is_opt_out(text: str) -> bool:

    normalized = normalize_text(text)

    phrases = (
        "stop",
        "unsubscribe",
        "opt out",
        "opt-out",
        "do not contact",
        "don't contact",
        "stop messaging",
        "stop calling",
        "message mat karo",
        "call mat karo",
        "संपर्क मत करो",
        "मैसेज मत करो",
        "बंद करो",
        "தொடர்பு கொள்ள வேண்டாம்",
        "செய்தி அனுப்ப வேண்டாம்"
    )

    return any(
        re.search(
            r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
            normalized
        )
        for phrase in phrases
    )


def is_human_help(text: str) -> bool:

    normalized = normalize_text(text)

    phrases = (
        "human agent",
        "customer care",
        "talk to a person",
        "human help",
        "agent se baat",
        "इंसान से बात",
        "மனித உதவி"
    )

    return any(
        phrase in normalized
        for phrase in phrases
    )


def contains_restricted_offer(text: str) -> bool:

    normalized = normalize_text(text)

    phrases = (
        "refund",
        "discount",
        "cashback",
        "free delivery",
        "money back",
        "रिफंड",
        "छूट",
        "பணத்தைத் திருப்பி",
        "தள்ளுபடி"
    )

    return any(
        phrase in normalized
        for phrase in phrases
    )