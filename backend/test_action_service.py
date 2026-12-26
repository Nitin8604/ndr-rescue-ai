from datetime import timedelta
from unittest.mock import AsyncMock

import pytest

from action_service import ActionService
from validators import today_ist


@pytest.fixture
def client():
    return AsyncMock()


@pytest.fixture
def service(client):
    return ActionService(client)


@pytest.mark.asyncio
async def test_reattempt_dispatch(service, client):

    await service.dispatch(
        "TEST-AWB",
        "reattempt",
        {
            "date": "2026-12-28",
            "slot": "morning"
        },
        "test-key-1"
    )

    client.schedule_reattempt.assert_awaited_once_with(
        awb="TEST-AWB",
        date="2026-12-28",
        slot="morning",
        note="Customer confirmed via NDR Rescue AI",
        idempotency_key="test-key-1"
    )


@pytest.mark.asyncio
async def test_address_dispatch(service, client):

    address = {
        "line1": "123 Test Street",
        "landmark": "Test School",
        "city": "Meerut",
        "pincode": "250001"
    }

    await service.dispatch(
        "TEST-AWB",
        "address",
        address,
        "test-key-2"
    )

    client.update_address.assert_awaited_once_with(
        awb="TEST-AWB",
        address=address,
        idempotency_key="test-key-2"
    )


@pytest.mark.asyncio
async def test_prepaid_dispatch(service, client):

    await service.dispatch(
        "TEST-AWB",
        "payment_mode",
        {"mode": "prepaid"},
        "test-key-3"
    )

    client.switch_to_prepaid.assert_awaited_once_with(
        awb="TEST-AWB",
        idempotency_key="test-key-3"
    )


@pytest.mark.asyncio
async def test_rto_dispatch(service, client):

    await service.dispatch(
        "TEST-AWB",
        "rto",
        {"reason": "Customer confirmed refusal"},
        "test-key-4"
    )

    client.confirm_rto.assert_awaited_once_with(
        awb="TEST-AWB",
        reason="Customer confirmed refusal",
        idempotency_key="test-key-4"
    )


@pytest.mark.asyncio
async def test_opt_out_dispatch(service, client):

    await service.dispatch(
        "TEST-AWB",
        "opt_out",
        {},
        "test-key-5"
    )

    client.opt_out.assert_awaited_once_with(
        awb="TEST-AWB",
        idempotency_key="test-key-5"
    )


def test_invalid_action(service):

    with pytest.raises(ValueError):

        service.validate_payload(
            "refund",
            {"amount": 500}
        )


def test_invalid_delivery_date(service):

    yesterday = today_ist() - timedelta(days=1)

    with pytest.raises(ValueError):

        service.validate_payload(
            "reattempt",
            {
                "date": yesterday.isoformat(),
                "slot": "morning"
            }
        )


def test_invalid_delivery_slot(service):

    day = today_ist()

    if day.weekday() == 6:
        day += timedelta(days=1)

    with pytest.raises(ValueError):

        service.validate_payload(
            "reattempt",
            {
                "date": day.isoformat(),
                "slot": "midnight"
            }
        )


def test_invalid_payment_mode(service):

    with pytest.raises(ValueError):

        service.validate_payload(
            "payment_mode",
            {"mode": "invalid"}
        )


def test_invalid_address(service):

    with pytest.raises(ValueError):

        service.validate_payload(
            "address",
            {
                "line1": "Test Street",
                "landmark": "School",
                "city": "Meerut",
                "pincode": "123"
            }
        )


@pytest.mark.asyncio
async def test_same_key_on_repeated_dispatch(
    service,
    client
):

    for _ in range(2):

        await service.dispatch(
            "TEST-AWB",
            "payment_mode",
            {"mode": "prepaid"},
            "stable-key"
        )

    calls = client.switch_to_prepaid.await_args_list

    assert len(calls) == 2

    assert (
        calls[0].kwargs["idempotency_key"]
        == calls[1].kwargs["idempotency_key"]
    )


def test_valid_opt_out(service):

    service.validate_payload("opt_out", {})
