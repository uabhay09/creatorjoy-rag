import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class RateLimiter:
    def __init__(self, max_calls: int, per_seconds: int):
        self.max_calls = max_calls
        self.per_seconds = per_seconds
        self._calls: dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.time()
        with self._lock:
            calls = self._calls[key]
            while calls and now - calls[0] > self.per_seconds:
                calls.popleft()
            if len(calls) >= self.max_calls:
                raise HTTPException(status_code=429, detail='Too many requests. Please slow down.')
            calls.append(now)


chat_limiter = RateLimiter(max_calls=30, per_seconds=60)       # 30 questions per minute
ingest_limiter = RateLimiter(max_calls=10, per_seconds=3600)   # 10 ingestions per hour


def client_key(request: Request) -> str:
    # Behind Railway's proxy the real address is in X-Forwarded-For
    forwarded = request.headers.get('x-forwarded-for')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.client.host if request.client else 'unknown'