import httpx
from config import settings

BASE_URL = "http://127.0.0.1:8000"

HEADERS = {
    "Authorization": "Bearer " +
    settings.TMS_API_KEY.get_secret_value()
}

with httpx.Client(
    base_url=BASE_URL,
    headers=HEADERS,
    timeout=60
) as client:

    print("=" * 55)
    print("HUMAN TAKEOVER LIVE TEST")
    print("=" * 55)

    response = client.get("/api/ops/dashboard")
    response.raise_for_status()

    conversations = response.json()["conversations"]

    eligible = [
        item for item in conversations
        if item["status"] == "escalated"
        and item["human_takeover"]
    ]

    if not eligible:
        print("No escalated conversation available.")
        raise SystemExit(1)

    conversation = eligible[0]
    cid = conversation["conversation_id"]

    print("AWB:", conversation["awb"])
    print("Conversation ID:", cid)

    endpoint = f"/api/ops/conversations/{cid}"

    # TEST 1: HUMAN TAKEOVER

    response = client.post(f"{endpoint}/takeover")
    response.raise_for_status()

    result = response.json()

    assert result["human_takeover"] is True
    assert result["state"] == "escalated"

    print("1. Human takeover: PASSED")

    # TEST 2: OPERATOR REPLY

    text = "Hello! I am your human delivery support agent."

    response = client.post(
        f"{endpoint}/reply",
        json={"text": text}
    )

    response.raise_for_status()

    assert response.json()["success"] is True

    print("2. Operator reply: PASSED")

    # TEST 3: CONVERSATION HISTORY

    response = client.get(endpoint)
    response.raise_for_status()

    details = response.json()

    assert details["state"] == "escalated"

    assert any(
        message["role"] == "operator"
        and message["text"] == text
        for message in details["messages"]
    )

    print("3. Operator message persistence: PASSED")

    # TEST 4: RESTRICTED OFFER

    response = client.post(
        f"{endpoint}/reply",
        json={"text": "We will give you a refund."}
    )

    assert response.status_code == 422

    print("4. Restricted offer protection: PASSED")

    # TEST 5: TENANT ISOLATION

    response = client.get(
        endpoint,
        headers={
            "Authorization": "Bearer invalid-test-key"
        }
    )

    assert response.status_code == 404

    print("5. Tenant isolation: PASSED")

    print("=" * 55)
    print("Total tests: 5")
    print("Passed: 5")
    print("Failed: 0")
    print("ALL HUMAN TAKEOVER TESTS PASSED")
    print("=" * 55)
