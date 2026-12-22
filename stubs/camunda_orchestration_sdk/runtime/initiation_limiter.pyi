from __future__ import annotations

from . import contract_kernel as kernel

__all__ = [
    "AsyncInitiationLimiter",
    "InitiationLimitError",
    "SyncInitiationLimiter",
    "make_limiter_state",
]

class InitiationLimitError(Exception):
    operation_id: str | None
    max_in_flight: int
    waited_ms: int
    def __init__(
        self,
        *,
        operation_id: str | None,
        max_in_flight: int,
        waited_ms: int,
        wait_expired: bool = False,
    ) -> None: ...

def make_limiter_state(
    max_in_flight: int, overflow: str, max_wait_ms: int
) -> kernel.InitiationLimiterState: ...

_MAX_WAIT_SLICE_MS = 3_600_000

def _wait_slice_s(max_wait_ms: int, waited_ms: int) -> float: ...

class SyncInitiationLimiter:
    def __init__(self, max_in_flight: int, overflow: str, max_wait_ms: int) -> None: ...
    @property
    def enabled(self) -> bool: ...
    @property
    def in_flight(self) -> int: ...
    def acquire(self, operation_id: str | None = None) -> bool: ...
    def release(self) -> None: ...

class AsyncInitiationLimiter:
    def __init__(self, max_in_flight: int, overflow: str, max_wait_ms: int) -> None: ...
    @property
    def enabled(self) -> bool: ...
    @property
    def in_flight(self) -> int: ...
    async def acquire(self, operation_id: str | None = None) -> bool: ...
    async def release(self) -> None: ...
