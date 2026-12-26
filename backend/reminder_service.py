from datetime import datetime, timezone, timedelta

from database import SessionLocal

from models import (
    Conversation,
    Shipment,
    Message,
    AuditLog
)


REMINDER_MESSAGES = {
    "en": (
        "Hello! Just a reminder about your pending "
        "delivery. Please let us know your preference. "
        "Reply STOP to opt out."
    ),

    "hinglish": (
        "Hello! Aapki delivery abhi pending hai. "
        "Please apni delivery preference batayein. "
        "Messages band karne ke liye STOP likhein."
    ),

    "hi": (
        "नमस्ते! आपकी डिलीवरी अभी बाकी है। "
        "कृपया अपनी डिलीवरी की सुविधा बताएं। "
        "संदेश बंद करने के लिए STOP लिखें।"
    ),

    "ta": (
        "வணக்கம்! உங்கள் டெலிவரி நிலுவையில் உள்ளது. "
        "உங்கள் விருப்பத்தைத் தெரிவிக்கவும். "
        "செய்திகளை நிறுத்த STOP என பதிலளிக்கவும்."
    )
}


class ReminderService:

    @staticmethod
    def is_eligible(
        conversation,
        shipment,
        now=None,
        delay_minutes=30
    ):

        now = now or datetime.now(timezone.utc)

        if shipment.opted_out:
            return False

        if conversation.human_takeover:
            return False

        if conversation.status != "active":
            return False

        if conversation.state != "started":
            return False

        if (conversation.reminder_count or 0) >= 1:
            return False

        if conversation.contacted_at is not None:
            return False

        if conversation.created_at is None:
            return False

        elapsed = now - conversation.created_at

        return elapsed >= timedelta(
            minutes=delay_minutes
        )


    def send_reminder(
        self,
        conversation_id,
        tenant_scope,
        delay_minutes=30
    ):

        with SessionLocal() as db:

            conversation = db.get(
                Conversation,
                conversation_id,
                with_for_update=True
            )

            if conversation is None:
                return {
                    "sent": False,
                    "reason": "not_found"
                }

            shipment = db.get(
                Shipment,
                conversation.shipment_id,
                with_for_update=True
            )

            if (
                shipment is None
                or shipment.tenant_scope != tenant_scope
            ):
                return {
                    "sent": False,
                    "reason": "not_found"
                }

            if not self.is_eligible(
                conversation,
                shipment,
                delay_minutes=delay_minutes
            ):
                return {
                    "sent": False,
                    "reason": "not_eligible"
                }

            reply = REMINDER_MESSAGES.get(
                conversation.language,
                REMINDER_MESSAGES["en"]
            )

            conversation.reminder_count = 1

            db.add(
                Message(
                    conversation_id=conversation.id,
                    role="assistant",
                    text=reply
                )
            )

            db.add(
                AuditLog(
                    shipment_id=shipment.id,
                    event_type="reminder_created",
                    masked_details={
                        "reminder_count": 1,
                        "language": conversation.language
                    }
                )
            )

            db.commit()

            return {
                "sent": True,
                "messages": [
                    {"text": reply}
                ]
            }
