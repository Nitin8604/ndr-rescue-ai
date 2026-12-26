import asyncio
import logging

from datetime import datetime, timezone, timedelta

from sqlalchemy import select

from database import SessionLocal
from models import Conversation, Shipment
from reminder_service import ReminderService


logger = logging.getLogger(__name__)

CHECK_INTERVAL_SECONDS = 60
REMINDER_DELAY_MINUTES = 30
BATCH_SIZE = 100


def run_reminder_cycle():

    cutoff = (
        datetime.now(timezone.utc)
        - timedelta(minutes=REMINDER_DELAY_MINUTES)
    )

    with SessionLocal() as db:

        statement = (
            select(
                Conversation.id,
                Shipment.tenant_scope
            )
            .join(
                Shipment,
                Shipment.id == Conversation.shipment_id
            )
            .where(
                Conversation.status == "active",
                Conversation.state == "started",
                Conversation.reminder_count == 0,
                Conversation.human_takeover.is_(False),
                Conversation.contacted_at.is_(None),
                Conversation.created_at <= cutoff,
                Shipment.opted_out.is_(False)
            )
            .order_by(Conversation.created_at)
            .limit(BATCH_SIZE)
        )

        candidates = db.execute(statement).all()

    service = ReminderService()

    sent = 0
    failed = 0

    for conversation_id, tenant_scope in candidates:

        try:

            result = service.send_reminder(
                conversation_id=conversation_id,
                tenant_scope=tenant_scope,
                delay_minutes=REMINDER_DELAY_MINUTES
            )

            if result.get("sent"):
                sent += 1

        except Exception:

            failed += 1

            logger.warning(
                "Reminder processing failed."
            )

    return {
        "checked": len(candidates),
        "sent": sent,
        "failed": failed
    }


async def reminder_scheduler():

    logger.info("Reminder scheduler started.")

    while True:

        try:

            result = await asyncio.to_thread(
                run_reminder_cycle
            )

            if result["sent"]:

                logger.info(
                    "Reminders created: %s",
                    result["sent"]
                )

        except asyncio.CancelledError:

            raise

        except Exception:

            logger.warning(
                "Reminder cycle failed."
            )

        await asyncio.sleep(
            CHECK_INTERVAL_SECONDS
        )
