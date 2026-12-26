import asyncio
import httpx

from datetime import timedelta
from sqlalchemy import select

from config import settings
from database import SessionLocal
from models import Conversation, TMSAction
from tms_client import TMSClient
from validators import today_ist


BASE_URL = "http://127.0.0.1:8000"

API_KEY = settings.TMS_API_KEY.get_secret_value()


CASES = [
    {
        "language": "en",
        "awb": "DLV1F6E100022",
        "message": "tomorrow morning",
        "confirmation": "YES",
        "expected_reply": "Your delivery has been rescheduled."
    },
    {
        "language": "hinglish",
        "awb": "DLV1F6E100026",
        "message": "kal subah delivery karo",
        "confirmation": "haan",
        "expected_reply": "Aapki delivery reschedule kar di gayi hai."
    },
    {
        "language": "hi",
        "awb": "DLV1F6E100027",
        "message": "कल सुबह डिलीवरी करो",
        "confirmation": "हाँ",
        "expected_reply": "आपकी डिलीवरी का समय बदल दिया गया है।"
    },
    {
        "language": "ta",
        "awb": "DLV1F6E100036",
        "message": "நாளை காலை",
        "confirmation": "ஆம்",
        "expected_reply": "உங்கள் டெலிவரி மறுதிட்டமிடப்பட்டது."
    }
]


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
            "language": conversation.language,
            "state": conversation.state,
            "outcome": conversation.outcome,
            "actions": [
                {
                    "type": action.action_type,
                    "status": action.status
                }
                for action in actions
            ]
        }


async def send(client, cid, text):

    print("Customer:", text)

    response = await client.post(
        f"{BASE_URL}/api/eval/conversations/{cid}/messages",
        json={"text": text}
    )

    assert response.status_code == 200, (
        f"HTTP error: {response.status_code}"
    )

    messages = response.json()["messages"]

    reply = "\n".join(
        message["text"]
        for message in messages
    )

    print("AI:", reply)

    return reply


async def test_language(client, tms, case):

    language = case["language"]
    awb = case["awb"]

    print("\n" + "=" * 60)
    print("LANGUAGE:", language.upper())
    print("AWB:", awb)
    print("=" * 60)

    expected_date = (
        today_ist() + timedelta(days=1)
    ).isoformat()

    original = await tms.get_shipment(awb)

    assert original.get("status") == "NDR", (
        "Shipment is no longer a fresh NDR."
    )

    response = await client.post(
        f"{BASE_URL}/api/eval/conversations",
        json={
            "awb": awb,
            "tms_api_key": API_KEY
        }
    )

    assert response.status_code == 200

    data = response.json()

    cid = data["conversation_id"]

    print("Conversation ID:", cid)

    for message in data["messages"]:
        print("AI:", message["text"])

    # Test multilingual intent detection.

    reply = await send(
        client,
        cid,
        case["message"]
    )

    data = snapshot(cid)

    print("Detected language:", data["language"])
    print("State:", data["state"])

    assert data["language"] == language

    assert data["state"] == "awaiting_confirmation"

    assert expected_date in reply

    assert len(data["actions"]) == 0

    # Verify no write before confirmation.

    before = await tms.get_shipment(awb)

    assert before.get("next_attempt") == (
        original.get("next_attempt")
    )

    print("No premature TMS write: PASSED")

    # Confirm using customer's language.

    reply = await send(
        client,
        cid,
        case["confirmation"]
    )

    data = snapshot(cid)

    assert data["state"] == "resolved"

    assert data["language"] == language

    assert data["outcome"] == "reattempt"

    assert len(data["actions"]) == 1

    assert data["actions"][0]["status"] == "succeeded"

    assert reply == case["expected_reply"], (
        "Localized response mismatch"
    )

    # Verify actual TMS write-back.

    updated = await tms.get_shipment(awb)

    next_attempt = updated.get("next_attempt") or {}

    assert next_attempt.get("date") == expected_date

    assert next_attempt.get("slot") == "morning"

    print("Actual TMS date:", next_attempt.get("date"))
    print("Actual TMS slot:", next_attempt.get("slot"))

    # Verify duplicate confirmation protection.

    await send(
        client,
        cid,
        case["confirmation"]
    )

    assert len(snapshot(cid)["actions"]) == 1

    print("Duplicate protection: PASSED")

    print(language.upper(), "LIVE TEST PASSED")


async def main():

    tomorrow = today_ist() + timedelta(days=1)

    if tomorrow.weekday() == 6:

        print(
            "Tomorrow is Sunday. "
            "Use another valid delivery date."
        )

        return

    tms = TMSClient()

    passed = 0
    failed = 0

    try:

        async with httpx.AsyncClient(
            timeout=300
        ) as client:

            for case in CASES:

                try:

                    await test_language(
                        client,
                        tms,
                        case
                    )

                    passed += 1

                except Exception as exc:

                    failed += 1

                    print(
                        "FAILED:",
                        case["language"],
                        type(exc).__name__
                    )

                    if isinstance(exc, AssertionError):
                        print(str(exc))

        print("\n" + "=" * 60)
        print("MULTILINGUAL LIVE TEST SUMMARY")
        print("=" * 60)

        print("Total:", len(CASES))
        print("Passed:", passed)
        print("Failed:", failed)

        print(
            "Success rate:",
            f"{passed / len(CASES) * 100:.2f}%"
        )

        if failed:

            raise SystemExit(1)

        print("ALL MULTILINGUAL LIVE TESTS PASSED")

    finally:

        await tms.close()


if __name__ == "__main__":
    asyncio.run(main())
