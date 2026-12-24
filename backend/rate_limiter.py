import asyncio
import time
from collections import deque


class RateLimiter:

    def __init__(self, max_requests=30, period=60):

        self.max_requests = max_requests
        self.period = period
        self.requests = deque()
        self.lock = asyncio.Lock()

    async def acquire(self):

        while True:

            async with self.lock:

                now = time.monotonic()

                while (
                    self.requests
                    and now - self.requests[0] >= self.period
                ):
                    self.requests.popleft()

                if len(self.requests) < self.max_requests:

                    self.requests.append(now)
                    return

                wait_time = (
                    self.period
                    - (now - self.requests[0])
                )

            await asyncio.sleep(max(wait_time, 0.01))
