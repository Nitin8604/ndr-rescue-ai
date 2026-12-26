import pytest

from unittest.mock import AsyncMock

from agent import NDRAgent

from llm_client import LLMError

from schemas import Intent


@pytest.fixture
def llm():
    return AsyncMock()


@pytest.mark.asyncio
async def test_reschedule_intent(llm):

    llm.generate_json.return_value = {
        "language": "hinglish",
        "intent": "reschedule",
        "reply": "Aap delivery kab chahte hain?",
        "delivery_date": None,
        "delivery_slot": "morning",
        "address": None
    }

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "Mera parcel kal morning deliver kar dena",
        "CUSTOMER_NOT_REACHABLE",
        "hinglish"
    )

    assert result.intent == Intent.RESCHEDULE
    assert result.language.value == "hinglish"
    assert result.delivery_slot.value == "morning"


@pytest.mark.asyncio
async def test_stop_without_llm(llm):

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "STOP",
        "CUSTOMER_NOT_REACHABLE"
    )

    assert result.intent == Intent.OPT_OUT

    llm.generate_json.assert_not_called()


@pytest.mark.asyncio
async def test_human_help(llm):

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "I want to talk to a person",
        "ADDRESS_ISSUE"
    )

    assert result.intent == Intent.HUMAN_HELP

    llm.generate_json.assert_not_called()


@pytest.mark.asyncio
async def test_private_address_not_sent(llm):

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "Deliver to 123 Test Street",
        "ADDRESS_ISSUE"
    )

    assert result.intent == Intent.UNKNOWN

    llm.generate_json.assert_not_called()


@pytest.mark.asyncio
async def test_invalid_llm_response(llm):

    llm.generate_json.return_value = {
        "language": "invalid",
        "intent": "invalid"
    }

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "Deliver tomorrow",
        "FUTURE_DELIVERY_REQUESTED"
    )

    assert result.intent == Intent.UNKNOWN


@pytest.mark.asyncio
async def test_llm_failure(llm):

    llm.generate_json.side_effect = LLMError(
        "API unavailable"
    )

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "Deliver tomorrow",
        "FUTURE_DELIVERY_REQUESTED"
    )

    assert result.intent == Intent.UNKNOWN


@pytest.mark.asyncio
async def test_unauthorized_offer_blocked(llm):

    llm.generate_json.return_value = {
        "language": "en",
        "intent": "unknown",
        "reply": "We will give you a refund"
    }

    agent = NDRAgent(llm)

    result = await agent.analyze(
        "I want my parcel",
        "COD_NOT_READY"
    )

    assert "refund" not in result.reply.lower()


def test_initial_message(llm):

    agent = NDRAgent(llm)

    result = agent.initial_message(
        "COD_NOT_READY",
        "en"
    )

    assert "prepaid" in result.lower()