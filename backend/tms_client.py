import asyncio
import hashlib
import random
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import httpx

from config import settings
from rate_limiter import RateLimiter


class TMSClient:

    # Shared rate limiter for each API key
    _limiters = {}

    def __init__(self, api_key=None):

        self.api_key = (
            api_key
            or settings.TMS_API_KEY.get_secret_value()
        )

        key_hash = hashlib.sha256(
            self.api_key.encode()
        ).hexdigest()

        if key_hash not in self._limiters:

            self._limiters[key_hash] = RateLimiter(
                max_requests=settings.TMS_RATE_LIMIT,
                period=60
            )

        self.rate_limiter = self._limiters[key_hash]

        self.client = httpx.AsyncClient(
            base_url=settings.TMS_BASE_URL,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            timeout=settings.TMS_TIMEOUT_SECONDS
        )

    @staticmethod
    def retry_after_seconds(value):

        if not value:
            return 1.0

        try:
            return max(0, float(value))

        except ValueError:
            try:
                retry_date = parsedate_to_datetime(value)

                if retry_date.tzinfo is None:
                    retry_date = retry_date.replace(
                        tzinfo=timezone.utc
                    )

                return max(
                    0,
                    (
                        retry_date
                        - datetime.now(timezone.utc)
                    ).total_seconds()
                )

            except (ValueError, TypeError, OverflowError):
                return 1.0

    async def request(
        self,
        method,
        endpoint,
        params=None,
        json=None,
        idempotency_key=None
    ):

        method = method.upper()

        headers = {}

        if method == "POST":

            if not idempotency_key:
                raise ValueError(
                    "Write requests require an idempotency key"
                )

            headers["Idempotency-Key"] = idempotency_key

        for attempt in range(
            settings.TMS_MAX_RETRIES + 1
        ):

            await self.rate_limiter.acquire()

            try:

                response = await self.client.request(
                    method=method,
                    url=endpoint,
                    params=params,
                    json=json,
                    headers=headers
                )

            except httpx.TransportError:

                if attempt == settings.TMS_MAX_RETRIES:
                    raise

                delay = min(2 ** attempt, 30)
                await asyncio.sleep(
                    delay + random.uniform(0, 0.5)
                )

                continue

            if response.status_code == 429:

                if attempt == settings.TMS_MAX_RETRIES:
                    response.raise_for_status()

                delay = self.retry_after_seconds(
                    response.headers.get("Retry-After")
                )

                await asyncio.sleep(
                    delay + random.uniform(0, 0.5)
                )

                continue

            if 500 <= response.status_code < 600:

                if attempt == settings.TMS_MAX_RETRIES:
                    response.raise_for_status()

                delay = min(2 ** attempt, 30)

                await asyncio.sleep(
                    delay + random.uniform(0, 0.5)
                )

                continue

            response.raise_for_status()

            if not response.content:
                return {}

            return response.json()

    async def get_ndr_events(
        self,
        page=1,
        per_page=50,
        status="open",
        awb=None
    ):

        params = {
            "status": status,
            "page": page,
            "per_page": per_page
        }

        if awb:
            params["awb"] = awb

        return await self.request(
            "GET",
            "/v1/ndr",
            params=params
        )

    async def get_all_ndr_events(
        self,
        status="open"
    ):

        events = []
        page = 1
        visited_pages = set()

        while page is not None:

            if page in visited_pages:
                raise RuntimeError(
                    "Repeated pagination page detected"
                )

            visited_pages.add(page)

            result = await self.get_ndr_events(
                page=page,
                per_page=50,
                status=status
            )

            events.extend(result["data"])

            page = result["next_page"]

        return events

    async def get_shipment(self, awb):

        awb = quote(str(awb), safe="")

        return await self.request(
            "GET",
            f"/v1/shipments/{awb}"
        )

    async def check_pincode(self, pincode):

        pincode = quote(str(pincode), safe="")

        return await self.request(
            "GET",
            f"/v1/pincodes/{pincode}"
        )

    async def schedule_reattempt(
        self, awb, date, slot, idempotency_key, note=""
    ):

        awb = quote(str(awb), safe="")

        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/reattempt",
            json={
                "date": date,
                "slot": slot,
                "note": note
            },
            idempotency_key=idempotency_key
        )

    async def update_address(
        self, awb, address, idempotency_key
    ):

        awb = quote(str(awb), safe="")

        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/address",
            json=address,
            idempotency_key=idempotency_key
        )

    async def switch_to_prepaid(
        self, awb, idempotency_key
    ):

        awb = quote(str(awb), safe="")

        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/payment-mode",
            json={"mode": "prepaid"},
            idempotency_key=idempotency_key
        )

    async def confirm_rto(
        self, awb, reason, idempotency_key
    ):

        awb = quote(str(awb), safe="")

        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/rto",
            json={"reason": reason},
            idempotency_key=idempotency_key
        )

    async def opt_out(
        self, awb, idempotency_key
    ):

        awb = quote(str(awb), safe="")

        return await self.request(
            "POST",
            f"/v1/shipments/{awb}/opt-out",
            json={},
            idempotency_key=idempotency_key
        )

    async def close(self):

        await self.client.aclose()
