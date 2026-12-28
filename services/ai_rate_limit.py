"""Rate limiting for Brasaland AI requests."""

import math
import time
from collections import deque
from threading import Lock

from fastapi import HTTPException


class AIRateLimiter:
    def __init__(self, limit=20, window=60, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self.requests = deque()
        self.lock = Lock()

    def check(self):
        with self.lock:
            now = self.clock()

            while self.requests and self.requests[0] <= now - self.window:
                self.requests.popleft()

            if len(self.requests) >= self.limit:
                retry = math.ceil(
                    self.window - (now - self.requests[0])
                )

                raise HTTPException(
                    status_code=429,
                    detail="Too many AI requests. Please retry later.",
                    headers={"Retry-After": str(max(1, retry))},
                )

            self.requests.append(now)


agent_limiter = AIRateLimiter()
