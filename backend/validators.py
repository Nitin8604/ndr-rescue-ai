from datetime import (
    date,
    datetime,
    timedelta,
    timezone
)


IST = timezone(timedelta(hours=5, minutes=30))

VALID_SLOTS = {
    "morning",
    "afternoon",
    "evening"
}


def today_ist() -> date:
    return datetime.now(IST).date()


def validate_delivery_date(
    delivery_date: date,
    today: date | None = None
) -> tuple[bool, str]:

    today = today or today_ist()

    if delivery_date < today:
        return False, "Delivery date cannot be in the past."

    if delivery_date > today + timedelta(days=3):
        return False, "Select a date within the next 3 days."

    if delivery_date.weekday() == 6:
        return False, "Sunday delivery is not available."

    return True, "Valid delivery date."


def validate_delivery_slot(
    slot: str
) -> tuple[bool, str]:

    if slot not in VALID_SLOTS:
        return False, "Invalid delivery slot."

    return True, "Valid delivery slot."


def validate_pincode(
    pincode: str
) -> tuple[bool, str]:

    if (
        len(pincode) != 6
        or not pincode.isascii()
        or not pincode.isdigit()
        or pincode.startswith("0")
    ):
        return False, "Enter a valid six-digit pincode."

    return True, "Valid pincode format."