import asyncio
from unittest.mock import AsyncMock

import httpx
import pytest
import pytest_asyncio

from tms_client import TMSClient
from rate_limiter import RateLimiter


@pytest_asyncio.fixture
async def make_client(monkeypatch):

    clients = []

    async def factory(handler):

        tms = TMSClient(api_key="test-api-key")

        await tms.client.aclose()

        tms.client = httpx.AsyncClient(
            base_url="https://mock-tms.test",
            transport=httpx.MockTransport(handler),
            headers={
                "Authorization": "Bearer test-api-key"
            }
        )

        # Disable real waiting for HTTP tests
        tms.rate_limiter = RateLimiter(
            max_requests=1000,
            period=60
        )

        clients.append(tms)

        return tms

    # Simulate retry delays without waiting
    monkeypatch.setattr(
        "tms_client.asyncio.sleep",
        AsyncMock()
    )

    yield factory

    for client in clients:
        await client.close()


# TEST 1: Successful API request

@pytest.mark.asyncio
async def test_successful_request(make_client):

    def handler(request):

        assert request.headers["Authorization"] == (
            "Bearer test-api-key"
        )

        return httpx.Response(
            200,
            json={"status": "success"}
        )

    tms = await make_client(handler)

    result = await tms.request("GET", "/test")

    assert result["status"] == "success"


# TEST 2: Retry after HTTP 500

@pytest.mark.asyncio
async def test_retry_on_500(make_client):

    calls = 0

    def handler(request):

        nonlocal calls
        calls += 1

        if calls == 1:
            return httpx.Response(500)

        return httpx.Response(
            200,
            json={"status": "success"}
        )

    tms = await make_client(handler)

    result = await tms.request("GET", "/test")

    assert calls == 2
    assert result["status"] == "success"

    asyncio.sleep.assert_awaited_once()

    delay = asyncio.sleep.await_args.args[0]

    assert 1 <= delay <= 1.5


# TEST 3: Respect HTTP 429 Retry-After

@pytest.mark.asyncio
async def test_retry_on_429(make_client):

    calls = 0

    def handler(request):

        nonlocal calls
        calls += 1

        if calls == 1:

            return httpx.Response(
                429,
                headers={"Retry-After": "2"}
            )

        return httpx.Response(
            200,
            json={"status": "success"}
        )

    tms = await make_client(handler)

    result = await tms.request("GET", "/test")

    assert calls == 2
    assert result["status"] == "success"

    asyncio.sleep.assert_awaited_once()

    delay = asyncio.sleep.await_args.args[0]

    assert delay >= 2


# TEST 4: Do not retry invalid credentials

@pytest.mark.asyncio
async def test_no_retry_on_401(make_client):

    calls = 0

    def handler(request):

        nonlocal calls
        calls += 1

        return httpx.Response(401)

    tms = await make_client(handler)

    with pytest.raises(httpx.HTTPStatusError):

        await tms.request("GET", "/test")

    assert calls == 1


# TEST 5: Retry network failure

@pytest.mark.asyncio
async def test_network_retry(make_client):

    calls = 0

    def handler(request):

        nonlocal calls
        calls += 1

        if calls == 1:

            raise httpx.ConnectError(
                "Simulated connection failure",
                request=request
            )

        return httpx.Response(
            200,
            json={"status": "success"}
        )

    tms = await make_client(handler)

    result = await tms.request("GET", "/test")

    assert calls == 2
    assert result["status"] == "success"


# TEST 6: Same idempotency key on retries

@pytest.mark.asyncio
async def test_idempotency_key(make_client):

    received_keys = []

    def handler(request):

        received_keys.append(
            request.headers.get("Idempotency-Key")
        )

        if len(received_keys) == 1:
            return httpx.Response(500)

        return httpx.Response(
            200,
            json={"status": "success"}
        )

    tms = await make_client(handler)

    result = await tms.request(
        "POST",
        "/test",
        json={"action": "reattempt"},
        idempotency_key="test-action-001"
    )

    assert result["status"] == "success"

    assert received_keys == [
        "test-action-001",
        "test-action-001"
    ]


# TEST 7: Reject write without idempotency key

@pytest.mark.asyncio
async def test_missing_idempotency_key(make_client):

    def handler(request):

        pytest.fail(
            "Unsafe write should not reach TMS"
        )

    tms = await make_client(handler)

    with pytest.raises(ValueError):

        await tms.request(
            "POST",
            "/test",
            json={"action": "reattempt"}
        )


# TEST 8: Pagination

@pytest.mark.asyncio
async def test_pagination(make_client):

    requested_pages = []

    def handler(request):

        page = int(request.url.params["page"])

        requested_pages.append(page)

        return httpx.Response(
            200,
            json={
                "data": [
                    {"ndr_id": f"NDR-{page}"}
                ],
                "page": page,
                "per_page": 50,
                "total": 3,
                "next_page": (
                    page + 1 if page < 3 else None
                )
            }
        )

    tms = await make_client(handler)

    events = await tms.get_all_ndr_events()

    assert len(events) == 3

    assert requested_pages == [1, 2, 3]


# TEST 9: Rate limiting

@pytest.mark.asyncio
async def test_rate_limiter():

    limiter = RateLimiter(
        max_requests=2,
        period=0.1
    )

    await limiter.acquire()
    await limiter.acquire()

    start = asyncio.get_running_loop().time()

    await limiter.acquire()

    elapsed = (
        asyncio.get_running_loop().time() - start
    )

    assert elapsed >= 0.08


# TEST 10: Prevent infinite pagination

@pytest.mark.asyncio
async def test_repeated_page(make_client):

    def handler(request):

        return httpx.Response(
            200,
            json={
                "data": [{"ndr_id": "NDR-1"}],
                "page": 1,
                "per_page": 50,
                "total": 100,
                "next_page": 1
            }
        )

    tms = await make_client(handler)

    with pytest.raises(
        RuntimeError,
        match="Repeated pagination"
    ):

        await tms.get_all_ndr_events()
