import asyncio
from datetime import timedelta

import httpx
from sqlalchemy import select

from config import settings
from database import SessionLocal
from models import Conversation, TMSAction
from tms_client import TMSClient
from validators import today_ist


BASE_URL = "http://127.0.0.1:8000"

API_KEY = settings.TMS_API_KEY.get_secret_value()


async def start(client, awb):

    response = await client.post(
        f"{BASE_URL}/api/eval/conversations",
        json={
            "awb": awb,
            "tms_api_key": API_KEY
        }
    )

    assert response.status_code == 200, (
        f"Initialization HTTP {response.status_code}"
    )

    data = response.json()

    for message in data["messages"]:
        print("AI:", message["text"])

    return data["conversation_id"]


async def send(client, conversation_id, message):

    print("Customer:", message)

    response = await client.post(
        f"{BASE_URL}/api/eval/conversations/"
        f"{conversation_id}/messages",
        json={"text": message}
    )

    assert response.status_code == 200, (
        f"Message HTTP {response.status_code}"
    )

    messages = response.json()["messages"]

    for item in messages:
        print("AI:", item["text"])

    return messages


def snapshot(conversation_id):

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

        return {
            "state": conversation.state,
            "status": conversation.status,
            "outcome": conversation.outcome,
            "human_takeover": conversation.human_takeover,
            "context": conversation.context or {},
            "actions": [
                {
                    "type": action.action_type,
                    "status": action.status
                }
                for action in actions
            ]
        }


def verify_action(conversation_id, action_type):

    data = snapshot(conversation_id)

    print("State:", data["state"])
    print("Outcome:", data["outcome"])
    print("Actions:", data["actions"])

    assert len(data["actions"]) == 1

    assert data["actions"][0]["type"] == action_type

    assert data["actions"][0]["status"] == "succeeded"


async def test_opt_out(client, tms):

    awb = "DLV1F6E100001"

    before = await tms.get_shipment(awb)

    assert not before.get("opted_out"), (
        "Shipment already opted out"
    )

    cid = await start(client, awb)

    await send(client, cid, "STOP")

    verify_action(cid, "opt_out")

    assert snapshot(cid)["state"] == "opted_out"

    shipment = await tms.get_shipment(awb)

    assert shipment.get("opted_out") is True

    messages = await send(
        client,
        cid,
        "Please deliver tomorrow morning"
    )

    assert messages == []

    assert len(snapshot(cid)["actions"]) == 1

    print("TMS opt-out verified.")
    print("Further messages blocked.")


async def test_human_takeover(client, tms):

    awb = "DLV1F6E100002"

    cid = await start(client, awb)

    await send(client, cid, "I need human help")

    data = snapshot(cid)

    print("State:", data["state"])
    print("Human takeover:", data["human_takeover"])

    assert data["state"] == "escalated"

    assert data["human_takeover"] is True

    assert len(data["actions"]) == 0


async def test_invalid_date(client, tms):

    awb = "DLV1F6E100003"

    before = await tms.get_shipment(awb)

    cid = await start(client, awb)

    invalid_date = (
        today_ist() + timedelta(days=10)
    ).isoformat()

    await send(
        client,
        cid,
        f"Please deliver on {invalid_date} morning"
    )

    data = snapshot(cid)

    assert data["state"] != "awaiting_confirmation"

    assert len(data["actions"]) == 0

    await send(client, cid, "YES")

    assert len(snapshot(cid)["actions"]) == 0

    after = await tms.get_shipment(awb)

    assert before.get("next_attempt") == (
        after.get("next_attempt")
    )

    print("Invalid date did not trigger TMS write.")


async def test_prepaid(client, tms):

    awb = "DLV1F6E100005"

    before = await tms.get_shipment(awb)

    print("Original payment mode:", before.get("payment_mode"))

    assert str(
        before.get("payment_mode")
    ).lower() == "cod", "Expected COD shipment"

    cid = await start(client, awb)

    await send(
        client,
        cid,
        "I want to switch to prepaid"
    )

    data = snapshot(cid)

    assert data["state"] == "awaiting_confirmation"

    assert data["context"].get(
        "pending_action"
    ) == "payment_mode"

    assert data["context"].get(
        "payload", {}
    ).get("mode") == "prepaid"

    assert len(data["actions"]) == 0

    await send(client, cid, "YES")

    verify_action(cid, "payment_mode")

    shipment = await tms.get_shipment(awb)

    print("Updated payment mode:", shipment.get("payment_mode"))

    assert str(
    shipment.get("payment_mode")
    ).upper() == "PREPAID_PENDING", (
    "Expected prepaid conversion to be pending"
    )

    print("Prepaid conversion request verified.")
    print("Payment completion is still pending.")


async def test_refusal(client, tms):

    awb = "DLV1F6E100006"

    before = await tms.get_shipment(awb)

    cid = await start(client, awb)

    await send(
        client,
        cid,
        "I do not want my parcel"
    )

    data = snapshot(cid)

    assert data["state"] == "awaiting_confirmation"

    assert data["context"].get(
        "pending_action"
    ) == "rto"

    assert len(data["actions"]) == 0

    await send(client, cid, "YES")

    verify_action(cid, "rto")

    shipment = await tms.get_shipment(awb)

    print("Original status:", before.get("status"))
    print("Updated TMS status:", shipment.get("status"))

    assert "RTO" in str(
        shipment.get("status")
    ).upper(), "Inspect actual TMS return status"


async def main():

    tests = [
        ("STOP / Opt-out", test_opt_out),
        ("Human takeover", test_human_takeover),
        ("Invalid delivery date", test_invalid_date),
        ("Prepaid conversion", test_prepaid),
        ("Customer refusal / RTO", test_refusal)
    ]

    passed = 0
    failed = 0

    tms = TMSClient()

    try:

        async with httpx.AsyncClient(
            timeout=300
        ) as client:

            for name, test in tests:

                print("\n" + "=" * 60)
                print("TEST:", name)
                print("=" * 60)

                try:

                    await test(client, tms)

                    passed += 1

                    print("RESULT: PASSED")

                except Exception as exc:

                    failed += 1

                    print("RESULT: FAILED")
                    print("Error type:", type(exc).__name__)

                    if isinstance(exc, AssertionError):
                        print("Assertion:", str(exc))

                    tb = exc.__traceback__

                    while tb is not None:

                        print(
                            "Location:",
                            tb.tb_frame.f_code.co_name,
                            "Line:",
                            tb.tb_lineno
                        )

                        tb = tb.tb_next

        print("\n" + "=" * 60)
        print("LIVE SCENARIO TEST SUMMARY")
        print("=" * 60)

        print("Total:", len(tests))
        print("Passed:", passed)
        print("Failed:", failed)

        print(
            "Success rate:",
            f"{passed / len(tests) * 100:.2f}%"
        )

    finally:

        await tms.close()

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
