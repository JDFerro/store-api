import pytest

from app.domain.errors import TooManyAttemptsError
from app.security.rate_limit import LoginRateLimiter


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def make(clock):
    return LoginRateLimiter(max_attempts=3, lock_seconds=60, clock=clock)


def test_locks_after_max_failures_and_unlocks_after_the_delay():
    clock = Clock()
    limiter = make(clock)
    for _ in range(3):
        limiter.check("juan")
        limiter.record_failure("juan")
    with pytest.raises(TooManyAttemptsError) as error:
        limiter.check("juan")
    assert 1 <= error.value.retry_after <= 61
    clock.now += 61
    limiter.check("juan")  # no longer locked


def test_failures_are_tracked_per_key():
    limiter = make(Clock())
    for _ in range(3):
        limiter.record_failure("juan")
    limiter.check("maria")  # unaffected


def test_success_resets_the_counter():
    limiter = make(Clock())
    limiter.record_failure("juan")
    limiter.record_failure("juan")
    limiter.reset("juan")
    limiter.record_failure("juan")
    limiter.check("juan")  # only one failure counted
