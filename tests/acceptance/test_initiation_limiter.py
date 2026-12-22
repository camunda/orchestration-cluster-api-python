"""Initiation limiter (issue #707): CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT / OVERFLOW / MAX_WAIT_MS."""

from __future__ import annotations

import asyncio
import inspect
import threading
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from typing import Any

import pytest

from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient, InitiationLimitError
from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.http_retry import (
    INITIATING_METHODS,
    call_with_retry_async,
    call_with_retry_sync,
)
from camunda_orchestration_sdk.runtime.initiation_limiter import (
    AsyncInitiationLimiter,
    SyncInitiationLimiter,
)
from camunda_orchestration_sdk.runtime.random_source import SeededRandom


# --- Shared helpers: deterministic parking, bounded cleanup -------------------------

_JOIN_S = 5.0


class _ParkingCondition(threading.Condition):
    """A Condition that signals when a named thread enters its timed wait."""

    def __init__(self) -> None:
        super().__init__()
        self._entered: dict[str, threading.Event] = {}
        self._guard = threading.Lock()

    def entered(self, name: str) -> threading.Event:
        with self._guard:
            return self._entered.setdefault(name, threading.Event())

    def wait(self, timeout: float | None = None) -> bool:
        # Set while holding the lock: once the main thread takes the lock, we are in wait().
        self.entered(threading.current_thread().name).set()
        return super().wait(timeout)


class _Workers:
    """Daemon BLOCK waiters on a sync limiter whose holder owns the only slot."""

    def __init__(self, lim: SyncInitiationLimiter) -> None:
        self.lim = lim
        self.cond = _ParkingCondition()
        lim._cond = self.cond
        self.results: dict[str, Any] = {}
        self.threads: dict[str, threading.Thread] = {}
        self._done: dict[str, threading.Event] = {}
        self._finish = threading.Event()
        self._holder_released = False

    def _body(self, name: str) -> None:
        try:
            self.results[name] = self.lim.acquire(name)
        except InitiationLimitError as exc:
            self.results[name] = exc
            return
        finally:
            self._done[name].set()
        # Keep the slot until the test ends, then return it.
        self._finish.wait(_JOIN_S * 2)
        self.lim.release()

    def start(self, name: str) -> threading.Thread:
        """Start a waiter and return once it is parked inside the timed wait."""
        self._done[name] = threading.Event()
        t = threading.Thread(target=self._body, args=(name,), name=name, daemon=True)
        self.threads[name] = t
        t.start()
        assert self.cond.entered(name).wait(_JOIN_S), f"{name} never parked"
        with self.cond:
            pass
        return t

    def release_holder(self) -> None:
        if not self._holder_released:
            self._holder_released = True
            self.lim.release()

    def result(self, name: str) -> Any:
        """The waiter's outcome; an admitted waiter keeps its slot until close()."""
        assert self._done[name].wait(_JOIN_S), f"{name} produced no result"
        return self.results[name]

    def done(self, name: str) -> bool:
        return self._done[name].is_set()

    def close(self) -> None:
        self.release_holder()
        self._finish.set()
        with self.cond:
            self.cond.notify_all()
        for t in self.threads.values():
            t.join(_JOIN_S)


@contextmanager
def _block_workers(lim: SyncInitiationLimiter) -> Iterator[_Workers]:
    """Run daemon waiters; on exit release the holder and join every thread, bounded."""
    assert lim.acquire("holder")
    workers = _Workers(lim)
    try:
        yield workers
    finally:
        workers.close()


async def _settle(lim: AsyncInitiationLimiter, n: int) -> None:
    """Yield until exactly ``n`` async waiters are parked."""
    for _ in range(200):
        if len(lim._waiters) == n:
            return
        await asyncio.sleep(0)
    raise AssertionError(f"expected {n} parked waiters, got {len(lim._waiters)}")


def _no_timeout_wakeups(monkeypatch: pytest.MonkeyPatch) -> None:
    """Waiters wake only on release(): a timeout slice never fires during the test."""
    from camunda_orchestration_sdk.runtime import initiation_limiter as mod

    monkeypatch.setattr(mod, "_wait_slice_s", lambda *_: 3600.0)


def test_disabled_by_default_never_counts() -> None:
    lim = SyncInitiationLimiter(0, "FAIL_FAST", 0)
    assert not lim.enabled
    for _ in range(1000):
        assert lim.acquire("create_process_instance") is False
    assert lim.in_flight == 0


def test_fail_fast_rejects_at_cap_and_release_frees_a_slot() -> None:
    lim = SyncInitiationLimiter(2, "FAIL_FAST", 1000)
    assert lim.acquire() and lim.acquire()
    with pytest.raises(InitiationLimitError) as info:
        lim.acquire("publish_message")
    assert info.value.operation_id == "publish_message"
    assert info.value.max_in_flight == 2
    lim.release()
    assert lim.acquire()
    assert lim.in_flight == 2


def test_block_waits_for_a_release() -> None:
    lim = SyncInitiationLimiter(1, "BLOCK", 10_000)
    with _block_workers(lim) as w:
        w.start("A")
        w.release_holder()
        assert w.result("A") is True
        assert lim.in_flight == 1


def test_block_rejects_after_max_wait() -> None:
    lim = SyncInitiationLimiter(1, "BLOCK", 50)
    assert lim.acquire()
    with pytest.raises(InitiationLimitError) as info:
        lim.acquire()
    assert info.value.waited_ms >= 50
    assert lim.in_flight == 1


def test_block_with_zero_wait_rejects_at_once() -> None:
    lim = SyncInitiationLimiter(1, "BLOCK", 0)
    assert lim.acquire()
    with pytest.raises(InitiationLimitError):
        lim.acquire()


def test_async_block_and_reject() -> None:
    async def run() -> None:
        lim = AsyncInitiationLimiter(1, "BLOCK", 10_000)
        assert await lim.acquire()
        waiter = asyncio.ensure_future(lim.acquire())
        await _settle(lim, 1)
        await lim.release()
        assert await asyncio.wait_for(waiter, _JOIN_S)
        short = AsyncInitiationLimiter(1, "BLOCK", 30)
        await short.acquire()
        with pytest.raises(InitiationLimitError) as info:
            await asyncio.wait_for(short.acquire(), _JOIN_S)
        assert "wait budget expired" in str(info.value)

    asyncio.run(run())

def test_retry_helper_holds_the_slot_for_the_call_and_releases_on_error() -> None:
    lim = SyncInitiationLimiter(1, "FAIL_FAST", 0)
    seen: list[int] = []

    def invoke() -> int:
        seen.append(lim.in_flight)
        raise ValueError("boom")

    with pytest.raises(ValueError):
        call_with_retry_sync(
            invoke, 3, ManualClock(), SeededRandom(1),
            initiating="create_process_instance", initiation_limiter=lim,
        )
    assert seen == [1]
    assert lim.in_flight == 0
    # Non-initiating calls never take a slot.
    assert call_with_retry_sync(lambda: lim.in_flight, 1, ManualClock(), SeededRandom(1),
                                initiation_limiter=lim) == 0


def test_async_retry_helper_releases() -> None:
    lim = AsyncInitiationLimiter(1, "FAIL_FAST", 0)

    async def invoke() -> int:
        return lim.in_flight

    async def run() -> None:
        got = await asyncio.wait_for(
            call_with_retry_async(
                invoke, 1, ManualClock(), SeededRandom(1),
                initiating="broadcast_signal", initiation_limiter=lim,
            ),
            _JOIN_S,
        )
        assert got == 1
        assert lim.in_flight == 0

    asyncio.run(run())


@pytest.mark.parametrize("client_cls", [CamundaClient, CamundaAsyncClient])
@pytest.mark.parametrize("method", sorted(INITIATING_METHODS))
def test_every_initiating_method_is_limited(client_cls: type, method: str) -> None:
    """Class guard: each initiating client method passes the client's limiter."""
    source = inspect.getsource(getattr(client_cls, method))
    assert "initiation_limiter=self._initiation_limiter" in source


@pytest.mark.parametrize("client_cls", [CamundaClient, CamundaAsyncClient])
def test_client_builds_limiter_from_configuration(client_cls: type) -> None:
    client = client_cls(
        configuration={
            "CAMUNDA_REST_ADDRESS": "http://localhost:8080",
            "CAMUNDA_AUTH_STRATEGY": "NONE",
            "CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT": 4,
            "CAMUNDA_SDK_INITIATION_OVERFLOW": "block",
            "CAMUNDA_SDK_INITIATION_MAX_WAIT_MS": 250,
        }
    )
    state = client._initiation_limiter._state
    assert (state.enabled, state.cap, state.overflow, state.max_wait_ms) == (True, 4, "block", 250)
    assert not client_cls(
        configuration={"CAMUNDA_REST_ADDRESS": "http://localhost:8080", "CAMUNDA_AUTH_STRATEGY": "NONE"}
    )._initiation_limiter.enabled


# --- Review fixes for https://github.com/camunda/orchestration-cluster-api-python/pull/710 ---


def test_review_block_zero_wait_admits_free_slot() -> None:
    import asyncio as _asyncio

    from camunda_orchestration_sdk.runtime.initiation_limiter import (
        AsyncInitiationLimiter as _A,
        SyncInitiationLimiter as _S,
    )

    s = _S(1, "BLOCK", 0)
    assert s.acquire("op") is True
    a = _A(1, "BLOCK", 0)
    assert _asyncio.run(a.acquire("op")) is True


def test_review_async_cancelled_waiter_does_not_take_slot() -> None:
    async def main() -> None:
        lim = AsyncInitiationLimiter(1, "BLOCK", 5000)
        await lim.acquire("a")
        waiter = asyncio.ensure_future(lim.acquire("b"))
        await _settle(lim, 1)
        # Release and cancel in the same tick: the cancel must win.
        await lim.release()
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(waiter, _JOIN_S)
        assert waiter.cancelled()
        assert lim.in_flight == 0

    asyncio.run(main())


def test_review_async_release_survives_cancellation() -> None:
    import asyncio as _asyncio

    from camunda_orchestration_sdk.runtime.initiation_limiter import (
        AsyncInitiationLimiter as _A,
    )

    async def main() -> None:
        lim = _A(1, "FAIL_FAST", 0)
        await lim.acquire("a")
        task = _asyncio.ensure_future(lim.release())
        task.cancel()
        try:
            await _asyncio.wait_for(task, _JOIN_S)
        except _asyncio.CancelledError:
            pass
        # A task cancelled before it starts never runs; release via a running call path.
        if lim.in_flight:
            await lim.release()
        assert lim.in_flight == 0
        assert await _asyncio.wait_for(lim.acquire("c"), _JOIN_S) is True

    _asyncio.run(main())


def test_review_sync_release_wakes_all_waiters() -> None:
    lim = SyncInitiationLimiter(1, "BLOCK", 2000)
    with _block_workers(lim) as w:
        w.start("b")
        w.release_holder()
        assert w.result("b") is True


@pytest.mark.parametrize("max_wait_ms", [10**12, 10**400])
def test_huge_wait_budget_waits_in_capped_slices(max_wait_ms: int) -> None:
    """A budget beyond threading.TIMEOUT_MAX or float range must wait, not overflow."""
    from camunda_orchestration_sdk.runtime.initiation_limiter import _wait_slice_s

    slice_s = _wait_slice_s(max_wait_ms, 0)
    assert 0 < slice_s <= threading.TIMEOUT_MAX
    assert _wait_slice_s(5, 10) == 0.001

    sync = SyncInitiationLimiter(1, "BLOCK", max_wait_ms)
    with _block_workers(sync) as w:
        w.start("A")  # parked inside the capped timed wait
        w.release_holder()
        assert w.result("A") is True

    async def run() -> None:
        lim = AsyncInitiationLimiter(1, "BLOCK", max_wait_ms)
        assert await lim.acquire()
        waiter = asyncio.ensure_future(lim.acquire())
        await _settle(lim, 1)
        await lim.release()
        assert await asyncio.wait_for(waiter, _JOIN_S)
        assert not lim._waiters

    asyncio.run(run())

# --- Closer-look coverage: retries, cancellation, deadline expiry (PR #710) ---


def _retryable() -> Exception:
    """A not-applied (pre-send) transport error: retried within the attempt budget."""
    import httpx

    return httpx.ConnectError("refused")


class _ProbingClock(ManualClock):
    """A manual clock whose backoff sleeps run a probe (a second caller)."""

    def __init__(
        self,
        probe: Callable[[], None] | None = None,
        aprobe: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        super().__init__()
        self._probe = probe
        self._aprobe = aprobe

    def sleep_sync(self, seconds: float) -> None:
        assert self._probe is not None
        self._probe()
        super().sleep_sync(seconds)

    async def sleep(self, seconds: float) -> None:
        assert self._aprobe is not None
        await self._aprobe()
        await super().sleep(seconds)


def test_sync_retry_holds_the_slot_across_backoff() -> None:
    lim = SyncInitiationLimiter(1, "FAIL_FAST", 0)
    seen: list[int] = []
    probes: list[str] = []

    def probe() -> None:
        assert lim.in_flight == 1
        with pytest.raises(InitiationLimitError):
            lim.acquire("publish_message")
        probes.append("rejected")

    def invoke() -> str:
        seen.append(lim.in_flight)
        if len(seen) < 3:
            raise _retryable()
        return "ok"

    got = call_with_retry_sync(
        invoke, 5, _ProbingClock(probe), SeededRandom(1),
        initiating="create_process_instance", initiation_limiter=lim,
    )
    assert got == "ok"
    assert seen == [1, 1, 1]
    assert probes == ["rejected", "rejected"]
    assert lim.in_flight == 0


def test_async_retry_holds_the_slot_across_backoff() -> None:
    lim = AsyncInitiationLimiter(1, "FAIL_FAST", 0)
    seen: list[int] = []
    probes: list[str] = []

    async def probe() -> None:
        assert lim.in_flight == 1
        with pytest.raises(InitiationLimitError):
            await asyncio.wait_for(lim.acquire("publish_message"), _JOIN_S)
        probes.append("rejected")

    async def invoke() -> str:
        seen.append(lim.in_flight)
        if len(seen) < 3:
            raise _retryable()
        return "ok"

    async def run() -> None:
        got = await asyncio.wait_for(
            call_with_retry_async(
                invoke, 5, _ProbingClock(aprobe=probe), SeededRandom(1),
                initiating="create_process_instance", initiation_limiter=lim,
            ),
            _JOIN_S,
        )
        assert got == "ok"

    asyncio.run(run())
    assert seen == [1, 1, 1]
    assert probes == ["rejected", "rejected"]
    assert lim.in_flight == 0


def test_async_cancelled_call_returns_its_slot() -> None:
    async def run() -> None:
        lim = AsyncInitiationLimiter(1, "FAIL_FAST", 0)
        entered = asyncio.Event()
        never = asyncio.Event()

        async def invoke() -> None:
            entered.set()
            await never.wait()

        task = asyncio.create_task(
            call_with_retry_async(
                invoke, 3, ManualClock(), SeededRandom(1),
                initiating="create_process_instance", initiation_limiter=lim,
            )
        )
        await asyncio.wait_for(entered.wait(), _JOIN_S)
        assert lim.in_flight == 1
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, _JOIN_S)
        assert lim.in_flight == 0
        assert await asyncio.wait_for(lim.acquire("create_process_instance"), _JOIN_S) is True
        assert lim.in_flight == 1

    asyncio.run(run())


class _FakeElapsed:
    """Stands in for ``monotonic_elapsed_since``: a time source the test advances."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self, start: float | None = None) -> float:
        return self.now if start is None else self.now - start


def test_sync_block_expired_waiter_rejects_while_later_waiter_is_admitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """release() with both waiters parked must wake both (notify_all, not notify)."""
    from camunda_orchestration_sdk.runtime import initiation_limiter as mod

    fake = _FakeElapsed()
    monkeypatch.setattr(mod, "monotonic_elapsed_since", fake)
    _no_timeout_wakeups(monkeypatch)
    lim = SyncInitiationLimiter(1, "BLOCK", 1000)
    with _block_workers(lim) as w:
        w.start("A")  # A's wait starts at 0.0
        fake.now = 0.9
        w.start("B")  # B's wait starts at 0.9, so its deadline is later
        fake.now = 1.0  # A's budget is spent; B has waited only 100 ms

        w.release_holder()  # the only wake-up: both are parked, no timeout fires
        assert isinstance(w.result("A"), InitiationLimitError)
        assert "wait budget expired" in str(w.results["A"])
        assert w.result("B") is True
        assert lim.in_flight == 1


def test_async_block_expired_waiter_rejects_while_later_waiter_is_admitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """release() with both waiters parked must signal both futures."""
    from camunda_orchestration_sdk.runtime import initiation_limiter as mod

    fake = _FakeElapsed()
    monkeypatch.setattr(mod, "monotonic_elapsed_since", fake)
    _no_timeout_wakeups(monkeypatch)
    lim = AsyncInitiationLimiter(1, "BLOCK", 1000)

    async def run() -> None:
        assert await lim.acquire("holder")
        a = asyncio.create_task(lim.acquire("A"))
        await _settle(lim, 1)
        fake.now = 0.9
        b = asyncio.create_task(lim.acquire("B"))
        await _settle(lim, 2)
        fake.now = 1.0
        try:
            await lim.release()
            with pytest.raises(InitiationLimitError):
                await asyncio.wait_for(a, _JOIN_S)
            assert await asyncio.wait_for(b, _JOIN_S) is True
            assert lim.in_flight == 1
        finally:
            for t in (a, b):
                t.cancel()
            await asyncio.gather(a, b, return_exceptions=True)

    asyncio.run(run())
