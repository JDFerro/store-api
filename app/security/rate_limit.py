"""In-memory login rate limiter (brute-force protection).

State lives in the process: it is correct for a single API instance. With
several instances behind a load balancer, move the counters to a shared store
such as Redis (see docs/ARCHITECTURE.md).
"""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from app.domain.errors import TooManyAttemptsError


@dataclass
class _Record:
    failures: int = 0
    locked_until: float = 0.0


class LoginRateLimiter:
    def __init__(
        self,
        *,
        max_attempts: int,
        lock_seconds: int,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._max_attempts = max_attempts
        self._lock_seconds = lock_seconds
        self._clock = clock
        self._records: dict[str, _Record] = {}
        self._mutex = threading.Lock()

    def check(self, key: str) -> None:
        """Raise TooManyAttemptsError while the key is locked."""
        with self._mutex:
            record = self._records.get(key)
            now = self._clock()
            if record and record.locked_until > now:
                raise TooManyAttemptsError(retry_after=int(record.locked_until - now) + 1)

    def record_failure(self, key: str) -> None:
        with self._mutex:
            record = self._records.setdefault(key, _Record())
            record.failures += 1
            if record.failures >= self._max_attempts:
                record.locked_until = self._clock() + self._lock_seconds
                record.failures = 0

    def reset(self, key: str) -> None:
        with self._mutex:
            self._records.pop(key, None)
