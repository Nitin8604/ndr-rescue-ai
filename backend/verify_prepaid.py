import asyncio

from tms_client import TMSClient
from database import SessionLocal
from models import Shipment, Conversation, TMSAction
from sqlalchemy import select
from config import settings
from conversation_service import ConversationService


AWB = "DLV1F6E100005"


async def main():

    tms = TMSClient()

    try:

        print("=" * 60)
        print("PREPAID CONVERSION VERIFICATION")
        print("=" * 60)

        shipment = await tms.get_shipment(AWB)

        mode = str(
            shipment.get("payment_mode")
        ).upper()

        print("AWB:", AWB)
        print("Actual TMS payment mode:", mode)

        assert mode == "PREPAID_PENDING"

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

            actions = db.scalars(
                select(TMSAction)
                .join(
                    Conversation,
                    TMSAction.conversation_id
                    == Conversation.id
                )
                .where(
                    Conversation.shipment_id == record.id,
                    TMSAction.action_type == "payment_mode",
                    TMSAction.status == "succeeded"
                )
            ).all()

            print("Successful payment actions:", len(actions))

            assert len(actions) == 1

            print("Stored database mode:", record.payment_mode)

            if str(record.payment_mode).upper() != mode:

                print(
                    "Database payment mode requires synchronization."
                )

        print("Conversion request: VERIFIED")
        print("Payment completion: PENDING")
        print("PREPAID VERIFICATION PASSED")

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
