import pytest

from unittest.mock import AsyncMock

from datetime import timedelta

from agent import NDRAgent
from schemas import Intent, DeliverySlot
from validators import today_ist


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,language",
    [
        ("tomorrow morning", "en"),
        ("kal subah delivery karo", "hinglish"),
        ("कल सुबह डिलीवरी करो", "hi"),
        ("நாளை காலை", "ta")
    ]
)
async def test_agent_multilingual_reschedule(
    message,
    language
):

    llm = AsyncMock()

    agent = NDRAgent(llm=llm)

    try:

        result = await agent.analyze(
            customer_message=message,
            reason="CUSTOMER_NOT_REACHABLE",
            language="en"
        )

        assert result.language.value == language

        assert result.intent == Intent.RESCHEDULE

        assert result.delivery_date == (
            today_ist() + timedelta(days=1)
        )

        assert result.delivery_slot == (
            DeliverySlot.MORNING
        )

        llm.generate_json.assert_not_awaited()

    finally:

        await agent.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,expected_intent",
    [
        (
            "पता बदलना है",
            Intent.UPDATE_ADDRESS
        ),
        (
            "address change karna hai",
            Intent.UPDATE_ADDRESS
        ),
        (
            "ப்ரீபெய்ட்",
            Intent.UNKNOWN
        ),
        (
            "प्रीपेड करना है",
            Intent.SWITCH_PREPAID
        ),
        (
            "எனக்கு பார்சல் வேண்டாம்",
            Intent.REFUSE
        )
    ]
)
async def test_agent_multilingual_intents(
    message,
    expected_intent
):

    llm = AsyncMock()

    agent = NDRAgent(llm=llm)

    try:

        result = await agent.analyze(
            customer_message=message,
            reason="ADDRESS_ISSUE",
            language="en"
        )

        assert result.intent == expected_intent

        llm.generate_json.assert_not_awaited()

    finally:

        await agent.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "STOP",
        "message mat karo",
        "मैसेज मत करो"
    ]
)
async def test_opt_out_has_priority(message):

    llm = AsyncMock()

    agent = NDRAgent(llm=llm)

    try:

        result = await agent.analyze(
            customer_message=message,
            reason="CUSTOMER_NOT_REACHABLE",
            language="en"
        )

        assert result.intent == Intent.OPT_OUT

        llm.generate_json.assert_not_awaited()

    finally:

        await agent.close()
