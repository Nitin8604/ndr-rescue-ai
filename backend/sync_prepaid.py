import asyncio

from sqlalchemy import select

from config import settings
from database import SessionLocal
from models import Shipment
from tms_client import TMSClient
from conversation_service import ConversationService


AWB = "DLV1F6E100005"


async def main():

    tms = TMSClient()

    try:

        print("=" * 60)
        print("PAYMENT STATUS SYNCHRONIZATION")
        print("=" * 60)

        shipment = await tms.get_shipment(AWB)

        actual_mode = shipment.get("payment_mode")

        assert actual_mode == "PREPAID_PENDING"

        scope = ConversationService.tenant_scope(
            settings.TMS_API_KEY.get_secret_value()
        )

        with SessionLocal() as db:

            record = db.scalar(
                select(Shipment).where(
                    Shipment.awb == AWB,
                    Shipment.tenant_scope == scope
                )
            )

            assert record is not None

            print("AWB:", AWB)
            print("Old database mode:", record.payment_mode)
            print("Actual TMS mode:", actual_mode)

            record.payment_mode = actual_mode

            db.commit()
            db.refresh(record)

            assert record.payment_mode == actual_mode

            print("New database mode:", record.payment_mode)

        print("Synchronization successful!")

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
