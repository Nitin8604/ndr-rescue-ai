import re

from datetime import timedelta

from schemas import (
    AgentResponse,
    Intent,
    DeliverySlot
)

from safety import normalize_text
from validators import today_ist


def detect_language(text, fallback="en"):

    if re.search(r"[\u0B80-\u0BFF]", text):
        return "ta"

    if re.search(r"[\u0900-\u097F]", text):
        return "hi"

    if re.search(
        r"\b(kal|aaj|parso|mujhe|mera|meri|"
        r"chahiye|nahi|haan|subah|shaam|"
        r"dopahar|karo|karna|bhej|hai)\b",
        text.casefold()
    ):
        return "hinglish"

    return fallback


def detect_local_intent(text, language="en"):

    normalized = normalize_text(text)

    language = detect_language(
        normalized,
        language
    )

    intent = Intent.UNKNOWN

    delivery_date = None
    delivery_slot = None

    # Recognize explicit refusal phrases.

    refusal_phrases = [
        "parcel nahi chahiye",
        "order nahi chahiye",
        "मुझे पार्सल नहीं चाहिए",
        "मुझे ऑर्डर नहीं चाहिए",
        "எனக்கு பார்சல் வேண்டாம்"
    ]

    prepaid_phrases = [
        "prepaid karna hai",
        "prepaid karo",
        "online payment karna hai",
        "ऑनलाइन भुगतान करना है",
        "प्रीपेड करना है",
        "ஆன்லைனில் பணம் செலுத்த வேண்டும்"
    ]

    address_phrases = [
        "address change karna hai",
        "address badalna hai",
        "mera address galat hai",
        "पता बदलना है",
        "मेरा पता गलत है",
        "முகவரியை மாற்ற வேண்டும்"
    ]

    if any(
        phrase == normalized
        for phrase in refusal_phrases
    ):
        intent = Intent.REFUSE

    elif any(
        phrase == normalized
        for phrase in prepaid_phrases
    ):
        intent = Intent.SWITCH_PREPAID

    elif any(
        phrase == normalized
        for phrase in address_phrases
    ):
        intent = Intent.UPDATE_ADDRESS

    else:

        # Use exact supported phrases for local
        # rescheduling to avoid guessing intent.

        date_phrases = {
            "today": 0,
            "tomorrow": 1,
            "aaj": 0,
            "kal": 1,
            "parso": 2,
            "आज": 0,
            "कल": 1,
            "परसों": 2,
            "இன்று": 0,
            "நாளை": 1,
            "நாளை மறுநாள்": 2
        }

        slot_phrases = {
            "morning": DeliverySlot.MORNING,
            "subah": DeliverySlot.MORNING,
            "सुबह": DeliverySlot.MORNING,
            "காலை": DeliverySlot.MORNING,

            "afternoon": DeliverySlot.AFTERNOON,
            "dopahar": DeliverySlot.AFTERNOON,
            "दोपहर": DeliverySlot.AFTERNOON,
            "மதியம்": DeliverySlot.AFTERNOON,

            "evening": DeliverySlot.EVENING,
            "shaam": DeliverySlot.EVENING,
            "शाम": DeliverySlot.EVENING,
            "மாலை": DeliverySlot.EVENING
        }

        allowed_suffixes = {
            "",
            "please",
            "delivery",
            "deliver",
            "delivery karo",
            "parcel bhej do",
            "deliver kar dena",
            "डिलीवरी करो",
            "पार्सल भेज दो",
            "டெலிவரி செய்யுங்கள்"
        }

        for date_word, days in date_phrases.items():

            for slot_word, slot in slot_phrases.items():

                prefix = f"{date_word} {slot_word}"

                if normalized == prefix:

                    delivery_date = (
                        today_ist()
                        + timedelta(days=days)
                    )

                    delivery_slot = slot

                    intent = Intent.RESCHEDULE

                    break

                if normalized.startswith(prefix + " "):

                    suffix = normalized[
                        len(prefix):
                    ].strip()

                    if suffix in allowed_suffixes:

                        delivery_date = (
                            today_ist()
                            + timedelta(days=days)
                        )

                        delivery_slot = slot

                        intent = Intent.RESCHEDULE

                        break

            if intent == Intent.RESCHEDULE:
                break

    if intent == Intent.UNKNOWN:
        return None

    return AgentResponse(
        language=language,
        intent=intent,
        reply="Delivery preference received.",
        delivery_date=delivery_date,
        delivery_slot=delivery_slot
    )

