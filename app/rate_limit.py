"""Per-client rate limiting for individual routes.

Clients are identified by the peer IP address in ``request.client``. Forwarding
headers are not read here: Uvicorn applies ``X-Forwarded-For`` only for proxies
listed in ``--forwarded-allow-ips`` (loopback by default). A remote proxy that is
not listed makes all of its senders share one limit. Never set it to ``*``.

Counts are held in memory, so each worker process or instance enforces its own
limit, and a restart clears it. Use shared storage before running more than one.
"""

import math
import time
from collections import deque
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute


class SlidingWindowLimiter:
    """Allows at most ``limit`` requests per key in any ``window`` seconds."""

    def __init__(
        self, limit: int, window: float, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self.reset()

    def reset(self) -> None:
        self._hits: dict[str, deque[float]] = {}
        self._next_sweep = 0.0

    def hit(self, key: str) -> float:
        """Record a request. Return 0 if allowed, else the seconds to wait.

        Rejected requests are not recorded, so they do not extend the wait.
        """
        now = self.clock()
        expired = now - self.window

        # Forget idle clients so that memory does not grow without bound.
        if now >= self._next_sweep:
            self._hits = {k: v for k, v in self._hits.items() if v[-1] > expired}
            self._next_sweep = now + self.window

        hits = self._hits.setdefault(key, deque())
        while hits and hits[0] <= expired:
            hits.popleft()

        if len(hits) >= self.limit:
            return hits[0] - expired

        hits.append(now)
        return 0


def rate_limited_route(limiter: SlidingWindowLimiter) -> type[APIRoute]:
    """Build a route class that applies ``limiter`` before reading the body."""

    class RateLimitedRoute(APIRoute):
        def get_route_handler(
            self,
        ) -> Callable[[Request], Coroutine[Any, Any, Response]]:
            handler = super().get_route_handler()

            async def limited_handler(request: Request) -> Response:
                key = request.client.host if request.client else "unknown"
                wait = limiter.hit(key)
                if wait:
                    return JSONResponse(
                        {"detail": "Rate limit exceeded"},
                        status_code=429,
                        headers={"Retry-After": str(math.ceil(wait))},
                    )
                return await handler(request)

            return limited_handler

    return RateLimitedRoute
