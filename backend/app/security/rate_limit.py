import os
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class CrawlRateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int) -> int | None:
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            events = self._events[key]
            while events and events[0] <= cutoff:
                events.popleft()
            if len(events) >= limit:
                return max(1, int(events[0] + window_seconds - now))
            events.append(now)
        return None


_limiter = CrawlRateLimiter()


def enforce_crawl_rate_limit(request: Request) -> None:
    limit = max(1, int(os.getenv("CRAWL_RATE_LIMIT", "10")))
    window = max(1, int(os.getenv("CRAWL_RATE_WINDOW_SECONDS", "60")))
    client_host = request.client.host if request.client else "unknown"
    retry_after = _limiter.check(client_host, limit, window)
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Crawl rate limit exceeded",
            headers={"Retry-After": str(retry_after)},
        )
