import asyncio
import json

from datetime import timedelta

import httpx
from sqlalchemy import select

from config import settings
from tms_client import TMSClient
from database import SessionLocal
from models import Conversation, TMSAction
from validators import today_ist


BASE_URL = "http://127.0.0.1:8000"
AWB = "DLV1F6E100000"


async def main():

    api_key = settings.TMS_API_KEY.get_secret_value()

    delivery_date = today_ist() + timedelta(days=1)

    # Sunday delivery is not allowed.
    if delivery_date.weekday() == 6:
        delivery_date += timedelta(days=1)

    expected_date = delivery_date.isoformat()

    tms = TMSClient()

    try:

        print("=" * 60)
        print("LIVE END-TO-END TEST")
        print("=" * 60)

        print("AWB:", AWB)
        print("Expected delivery date:", expected_date)

        before = await tms.get_shipment(AWB)

        print("\nSTEP 1: Original shipment")

        print("Status:", before.get("status"))
        print("Next attempt:", before.get("next_attempt"))

        async with httpx.AsyncClient(
            timeout=300
        ) as client:

            print("\nSTEP 2: Start conversation")

            response = await client.post(
                f"{BASE_URL}/api/eval/conversations",
                json={
                    "awb": AWB,
                    "tms_api_key": api_key
                }
            )

            print("HTTP status:", response.status_code)

            if response.status_code != 200:
                print(response.text)
                return

            data = response.json()

            conversation_id = data["conversation_id"]

            print("Conversation ID:", conversation_id)

            for message in data["messages"]:
                print("AI:", message["text"])

            message_url = (
                f"{BASE_URL}/api/eval/conversations/"
                f"{conversation_id}/messages"
            )

            print("\nSTEP 3: Request rescheduling")

            customer_message = (
                f"Please deliver on {expected_date} morning"
            )

            print("Customer:", customer_message)

            response = await client.post(
                message_url,
                json={"text": customer_message}
            )

            print("HTTP status:", response.status_code)

            if response.status_code != 200:
                print(response.text)
                return

            for message in response.json()["messages"]:
                print("AI:", message["text"])

            print("\nSTEP 4: Verify confirmation state")

            with SessionLocal() as db:

                conversation = db.get(
                    Conversation,
                    conversation_id
                )

                print("State:", conversation.state)

                context = conversation.context or {}

                pending = context.get("pending_action")
                payload = context.get("payload", {})

                assert conversation.state == (
                    "awaiting_confirmation"
                ), "Confirmation state not reached"

                assert pending == "reattempt"

                assert payload.get("date") == expected_date

                assert payload.get("slot") == "morning"

                existing = db.scalars(
                    select(TMSAction).where(
                        TMSAction.conversation_id
                        == conversation_id
                    )
                ).all()

                assert len(existing) == 0, (
                    "Action created before confirmation"
                )

            print("Confirmation verified successfully.")

            print("\nSTEP 5: Confirm delivery")

            print("Customer: YES")

            response = await client.post(
                message_url,
                json={"text": "YES"}
            )

            print("HTTP status:", response.status_code)

            if response.status_code != 200:
                print(response.text)
                return

            for message in response.json()["messages"]:
                print("AI:", message["text"])

            print("\nSTEP 6: Verify database action")

            with SessionLocal() as db:

                conversation = db.get(
                    Conversation,
                    conversation_id
                )

                actions = db.scalars(
                    select(TMSAction).where(
                        TMSAction.conversation_id
                        == conversation_id
                    )
                ).all()

                print("Conversation state:", conversation.state)
                print("Outcome:", conversation.outcome)
                print("Total actions:", len(actions))

                for action in actions:

                    print("Action:", action.action_type)
                    print("Status:", action.status)
                    print("Attempts:", action.attempts)

                assert len(actions) == 1

                assert actions[0].status == "succeeded"

                assert conversation.state == "resolved"

            print("\nSTEP 7: Verify actual TMS shipment")

            after = await tms.get_shipment(AWB)

            next_attempt = after.get("next_attempt")

            print("Updated status:", after.get("status"))

            print(
                "Updated next attempt:",
                json.dumps(next_attempt, default=str)
            )

            assert isinstance(next_attempt, dict), (
                "Inspect TMS next_attempt response format"
            )

            assert next_attempt.get("date") == expected_date

            assert next_attempt.get("slot") == "morning"

            print("\nSTEP 8: Duplicate confirmation test")

            response = await client.post(
                message_url,
                json={"text": "YES"}
            )

            assert response.status_code == 200

            with SessionLocal() as db:

                actions = db.scalars(
                    select(TMSAction).where(
                        TMSAction.conversation_id
                        == conversation_id
                    )
                ).all()

                print("Total actions after duplicate:", len(actions))

                assert len(actions) == 1

            print("\n" + "=" * 60)
            print("LIVE END-TO-END TEST PASSED")
            print("=" * 60)

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
