"""Client-side cap on concurrent initiating calls (issue #707, Ada ``initiation.*``).

Initiating calls (``create_process_instance``, ``create_deployment``, ``publish_message``,
``broadcast_signal``) can be capped per client with ``CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT``.
The cap is off by default (``0``), so existing users see no change. When the cap is
reached, ``CAMUNDA_SDK_INITIATION_OVERFLOW`` decides what happens to the next call:

* ``FAIL_FAST`` (default): raise :class:`InitiationLimitError` at once.
* ``BLOCK``: wait up to ``CAMUNDA_SDK_INITIATION_MAX_WAIT_MS`` for a slot, then raise
  :class:`InitiationLimitError`. A call is never admitted after its deadline. With
  ``CAMUNDA_SDK_INITIATION_MAX_WAIT_MS=0`` a full limiter rejects at once.

A slot is held for the whole call, retries included, and is released when the call
returns or raises. The decisions come from the contract kernel
(``initiation_acquire`` / ``initiation_release``).

The wait is a liveness bound, so it is measured on ``time.monotonic()``, never the
injected clock or wall time: pinning the client's clock or a wall-clock correction must
not hang a blocked caller or reject it early. The timer starts only once the caller
finds the limiter full, so a free slot is always taken.
"""

from __future__ import annotations

import asyncio
import threading
from .clock import monotonic_elapsed_since

from . import contract_kernel as kernel

__all__ = [
    "AsyncInitiationLimiter",
    "InitiationLimitError",
    "SyncInitiationLimiter",
    "make_limiter_state",
]


class InitiationLimitError(Exception):
    """An initiating call was rejected locally: the initiation limiter was full.

    The request was never sent, so it is safe to send again later.

    Attributes:
        operation_id: The SDK operation (e.g. ``create_process_instance``).
        max_in_flight: The configured cap.
        waited_ms: How long the call waited for a slot (``0`` with ``FAIL_FAST``).
    """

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
    ) -> None:
        self.operation_id = operation_id
        self.max_in_flight = max_in_flight
        self.waited_ms = waited_ms
        if wait_expired:
            # Occupancy may have changed as the deadline passed: report only the budget.
            detail = (
                f"the wait budget expired after {waited_ms} ms "
                f"(initiation cap {max_in_flight})"
            )
        else:
            detail = (
                f"the initiation cap of {max_in_flight} in-flight call(s) is reached"
            )
        super().__init__(f"{operation_id or 'call'} rejected: {detail}")


def make_limiter_state(
    max_in_flight: int, overflow: str, max_wait_ms: int
) -> kernel.InitiationLimiterState:
    """Kernel state from resolved settings; ``max_in_flight <= 0`` disables the limiter."""
    mode: kernel.InitiationOverflow = (
        "block" if overflow.upper() == "BLOCK" else "failFast"
    )
    return kernel.make_initiation_limiter(
        enabled=max_in_flight > 0,
        cap=max(max_in_flight, 1),
        overflow=mode,
        max_wait_ms=max(max_wait_ms, 0),
    )


# Longest single wait slice, in ms. Well below ``threading.TIMEOUT_MAX`` and float
# range; a longer budget is waited in slices while the deadline stays exact.
_MAX_WAIT_SLICE_MS = 3_600_000


def _wait_slice_s(max_wait_ms: int, waited_ms: int) -> float:
    """Seconds to wait for this slice: the remaining budget, capped, at least 1 ms."""
    remaining_ms = min(max(max_wait_ms - waited_ms, 1), _MAX_WAIT_SLICE_MS)
    return remaining_ms / 1000.0


class SyncInitiationLimiter:
    """Thread-safe limiter for the sync client."""

    def __init__(self, max_in_flight: int, overflow: str, max_wait_ms: int) -> None:
        self._state = make_limiter_state(max_in_flight, overflow, max_wait_ms)
        self._cond = threading.Condition()

    @property
    def enabled(self) -> bool:
        return self._state.enabled

    @property
    def in_flight(self) -> int:
        return self._state.in_flight

    def acquire(self, operation_id: str | None = None) -> bool:
        """Take a slot or raise :class:`InitiationLimitError`. Returns whether a slot is held."""
        if not self._state.enabled:
            return False
        start: float | None = None
        with self._cond:
            while True:
                waited_ms = (
                    0 if start is None else int(monotonic_elapsed_since(start) * 1000)
                )
                admission, self._state = kernel.initiation_acquire(
                    self._state, waited_ms
                )
                if admission == "admitted":
                    return True
                if admission == "rejected":
                    raise InitiationLimitError(
                        operation_id=operation_id,
                        max_in_flight=self._state.cap,
                        waited_ms=waited_ms,
                        wait_expired=start is not None,
                    )
                if start is None:
                    start = monotonic_elapsed_since()
                # Wake at the deadline at the latest, so it is never overrun unseen.
                self._cond.wait(
                    timeout=_wait_slice_s(self._state.max_wait_ms, waited_ms)
                )

    def release(self) -> None:
        with self._cond:
            self._state = kernel.initiation_release(self._state)
            # Wake every waiter: one whose deadline has passed rejects without taking
            # the slot, so a single notify could strand a waiter with time left.
            self._cond.notify_all()


class AsyncInitiationLimiter:
    """Limiter for the async client (one event loop).

    State changes run without awaiting, so they are atomic on the event loop and need
    no lock. Waiters park on per-waiter futures via ``asyncio.wait``, which never
    swallows the caller's cancellation (unlike ``wait_for`` on CPython < 3.12), and
    :meth:`release` never suspends, so a cancelled caller always returns its slot.
    """

    def __init__(self, max_in_flight: int, overflow: str, max_wait_ms: int) -> None:
        self._state = make_limiter_state(max_in_flight, overflow, max_wait_ms)
        # Dict (insertion-ordered) so each waiter's cleanup is O(1).
        self._waiters: dict[asyncio.Future[None], None] = {}

    @property
    def enabled(self) -> bool:
        return self._state.enabled

    @property
    def in_flight(self) -> int:
        return self._state.in_flight

    async def acquire(self, operation_id: str | None = None) -> bool:
        """Take a slot or raise :class:`InitiationLimitError`. Returns whether a slot is held."""
        if not self._state.enabled:
            return False
        start: float | None = None
        loop = asyncio.get_running_loop()
        while True:
            waited_ms = (
                0 if start is None else int(monotonic_elapsed_since(start) * 1000)
            )
            admission, self._state = kernel.initiation_acquire(self._state, waited_ms)
            if admission == "admitted":
                return True
            if admission == "rejected":
                raise InitiationLimitError(
                    operation_id=operation_id,
                    max_in_flight=self._state.cap,
                    waited_ms=waited_ms,
                    wait_expired=start is not None,
                )
            if start is None:
                start = monotonic_elapsed_since()
            fut: asyncio.Future[None] = loop.create_future()
            self._waiters[fut] = None
            try:
                # Wake at the deadline at the latest. Cancellation propagates.
                await asyncio.wait(
                    {fut}, timeout=_wait_slice_s(self._state.max_wait_ms, waited_ms)
                )
            finally:
                self._waiters.pop(fut, None)
                if not fut.done():
                    fut.cancel()

    async def release(self) -> None:
        # No await before the state change: cancellation cannot interrupt it.
        self._state = kernel.initiation_release(self._state)
        for fut in self._waiters:
            if not fut.done():
                fut.set_result(None)
