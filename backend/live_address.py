import asyncio

import httpx

from sqlalchemy import select

from config import settings
from database import SessionLocal
from models import Conversation, TMSAction
from tms_client import TMSClient


BASE_URL = "http://127.0.0.1:8000"

AWB = "DLV1F6E100013"

API_KEY = settings.TMS_API_KEY.get_secret_value()

EXPECTED_ADDRESS = {
    "line1": "12 Demo Colony",
    "landmark": "Near Test Park",
    "city": "Hyderabad",
    "pincode": "500090"
}


def heading(title):

    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def snapshot(conversation_id):

    with SessionLocal() as db:

        conversation = db.get(
            Conversation,
            conversation_id
        )

        assert conversation is not None

        actions = db.scalars(
            select(TMSAction).where(
                TMSAction.conversation_id
                == conversation_id
            )
        ).all()

        return {
            "state": conversation.state,
            "outcome": conversation.outcome,
            "context": conversation.context or {},
            "actions": [
                {
                    "type": action.action_type,
                    "status": action.status,
                    "attempts": action.attempts
                }
                for action in actions
            ]
        }


async def send(client, conversation_id, text):

    print("Customer:", text)

    response = await client.post(
        f"{BASE_URL}/api/eval/conversations/"
        f"{conversation_id}/messages",
        json={"text": text}
    )

    print("HTTP status:", response.status_code)

    assert response.status_code == 200, (
        "Customer message request failed"
    )

    messages = response.json()["messages"]

    for message in messages:

        print("AI:", message["text"])

    return messages


def format_address(address):

    return "; ".join(
        f"{key}: {value}"
        for key, value in address.items()
    )


async def main():

    tms = TMSClient()

    try:

        async with httpx.AsyncClient(
            timeout=300
        ) as client:

            heading("STEP 1: ORIGINAL SHIPMENT")

            original = await tms.get_shipment(AWB)

            print("AWB:", AWB)
            print("Status:", original.get("status"))

            assert original.get("status") == "NDR"

            original_address = original.get("address")

            assert isinstance(original_address, dict)

            assert not all(
                str(original_address.get(key)) == value
                for key, value in EXPECTED_ADDRESS.items()
            ), "Test address must differ from original address"

            valid_result = await tms.check_pincode(
                EXPECTED_ADDRESS["pincode"]
            )

            assert valid_result.get("valid") is True

            assert valid_result.get("serviceable") is True

            print("Target pincode is serviceable.")


            heading("STEP 2: START CONVERSATION")

            response = await client.post(
                f"{BASE_URL}/api/eval/conversations",
                json={
                    "awb": AWB,
                    "tms_api_key": API_KEY
                }
            )

            print("HTTP status:", response.status_code)

            assert response.status_code == 200

            data = response.json()

            cid = data["conversation_id"]

            print("Conversation ID:", cid)

            for message in data["messages"]:

                print("AI:", message["text"])


            heading("STEP 3: REQUEST ADDRESS CORRECTION")

            await send(
                client,
                cid,
                "I want to change my address"
            )

            data = snapshot(cid)

            print("State:", data["state"])

            assert data["state"] == "collecting_details"

            assert data["context"].get(
                "pending_action"
            ) == "address"

            assert len(data["actions"]) == 0

            print("Address correction intent verified.")


            heading("STEP 4: INVALID PINCODE FORMAT")

            invalid_address = {
                **EXPECTED_ADDRESS,
                "pincode": "123"
            }

            await send(
                client,
                cid,
                format_address(invalid_address)
            )

            data = snapshot(cid)

            assert data["state"] == "collecting_details"

            assert len(data["actions"]) == 0

            print("Invalid pincode format rejected.")


            heading("STEP 5: NON-SERVICEABLE PINCODE")

            rejected_address = {
                **EXPECTED_ADDRESS,
                "pincode": "999999"
            }

            await send(
                client,
                cid,
                format_address(rejected_address)
            )

            data = snapshot(cid)

            assert data["state"] == "collecting_details"

            assert len(data["actions"]) == 0

            print("Non-serviceable pincode rejected.")

            await send(client, cid, "YES")

            assert len(snapshot(cid)["actions"]) == 0

            print("Premature confirmation blocked.")


            heading("STEP 6: VALID CORRECTED ADDRESS")

            await send(
                client,
                cid,
                format_address(EXPECTED_ADDRESS)
            )

            data = snapshot(cid)

            print("State:", data["state"])

            assert data["state"] == "awaiting_confirmation"

            assert data["context"].get(
                "pending_action"
            ) == "address"

            assert data["context"].get(
                "payload"
            ) == EXPECTED_ADDRESS

            assert len(data["actions"]) == 0

            before_confirmation = await tms.get_shipment(
                AWB
            )

            assert before_confirmation.get(
                "address"
            ) == original_address

            print("Valid address accepted.")
            print("No write before customer confirmation.")


            heading("STEP 7: CONFIRM ADDRESS UPDATE")

            await send(
                client,
                cid,
                "YES"
            )

            data = snapshot(cid)

            print("State:", data["state"])
            print("Outcome:", data["outcome"])
            print("Actions:", data["actions"])

            assert data["state"] == "resolved"

            assert data["outcome"] == "address"

            assert len(data["actions"]) == 1

            assert data["actions"][0]["type"] == "address"

            assert data["actions"][0]["status"] == "succeeded"


            heading("STEP 8: VERIFY ACTUAL TMS ADDRESS")

            updated = await tms.get_shipment(AWB)

            actual_address = updated.get("address") or {}

            for field, expected in EXPECTED_ADDRESS.items():

                actual = str(
                    actual_address.get(field, "")
                ).strip()

                matched = actual == expected

                print(
                    field,
                    ":", "MATCH" if matched else "MISMATCH"
                )

                assert matched, (
                    f"Address field mismatch: {field}"
                )

            print("Actual TMS address update verified.")


            heading("STEP 9: DUPLICATE CONFIRMATION")

            await send(
                client,
                cid,
                "YES"
            )

            data = snapshot(cid)

            print(
                "Total actions:",
                len(data["actions"])
            )

            assert len(data["actions"]) == 1

            print("Duplicate write prevented.")


            heading("LIVE ADDRESS CORRECTION TEST PASSED")

            print("Invalid format rejection: PASSED")
            print("Serviceability rejection: PASSED")
            print("Customer confirmation: PASSED")
            print("TMS write-back: PASSED")
            print("Actual address verification: PASSED")
            print("Duplicate protection: PASSED")

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
