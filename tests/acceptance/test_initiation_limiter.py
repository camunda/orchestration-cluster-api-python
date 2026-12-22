"""Initiation limiter (issue #707): CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT / OVERFLOW / MAX_WAIT_MS."""

from __future__ import annotations

import asyncio
import inspect
import threading
from collections.abc import Awaitable, Callable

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
    assert lim.acquire()
    threading.Timer(0.05, lim.release).start()
    assert lim.acquire()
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

        async def later() -> None:
            await asyncio.sleep(0.05)
            await lim.release()

        task = asyncio.create_task(later())
        assert await lim.acquire()
        await task
        short = AsyncInitiationLimiter(1, "BLOCK", 30)
        await short.acquire()
        with pytest.raises(InitiationLimitError):
            await short.acquire()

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
        got = await call_with_retry_async(
            invoke, 1, ManualClock(), SeededRandom(1),
            initiating="broadcast_signal", initiation_limiter=lim,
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
    import asyncio as _asyncio

    from camunda_orchestration_sdk.runtime.initiation_limiter import (
        AsyncInitiationLimiter as _A,
    )

    async def main() -> None:
        lim = _A(1, "BLOCK", 5000)
        await lim.acquire("a")
        waiter = _asyncio.ensure_future(lim.acquire("b"))
        await _asyncio.sleep(0.01)
        # Release and cancel in the same tick: the cancel must win.
        await lim.release()
        waiter.cancel()
        try:
            await waiter
        except _asyncio.CancelledError:
            pass
        assert waiter.cancelled()
        assert lim.in_flight == 0

    _asyncio.run(main())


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
            await task
        except _asyncio.CancelledError:
            pass
        # A task cancelled before it starts never runs; release via a running call path.
        if lim.in_flight:
            await lim.release()
        assert lim.in_flight == 0
        assert await lim.acquire("c") is True

    _asyncio.run(main())


def test_review_sync_release_wakes_all_waiters() -> None:
    import threading as _threading

    from camunda_orchestration_sdk.runtime.initiation_limiter import (
        SyncInitiationLimiter as _S,
    )

    lim = _S(1, "BLOCK", 2000)
    lim.acquire("a")
    results: list[bool] = []
    t = _threading.Thread(target=lambda: results.append(lim.acquire("b")))
    t.start()
    import time as _time

    _time.sleep(0.05)
    lim.release()
    t.join(3)
    assert results == [True]


@pytest.mark.parametrize("max_wait_ms", [10**12, 10**400])
def test_huge_wait_budget_waits_in_capped_slices(max_wait_ms: int) -> None:
    """A budget beyond threading.TIMEOUT_MAX or float range must wait, not overflow."""
    from camunda_orchestration_sdk.runtime.initiation_limiter import _wait_slice_s

    slice_s = _wait_slice_s(max_wait_ms, 0)
    assert 0 < slice_s <= threading.TIMEOUT_MAX
    assert _wait_slice_s(5, 10) == 0.001

    sync = SyncInitiationLimiter(1, "BLOCK", max_wait_ms)
    assert sync.acquire()
    got: list[bool] = []
    t = threading.Thread(target=lambda: got.append(sync.acquire()))
    t.start()
    threading.Timer(0.05, sync.release).start()
    t.join(timeout=5)
    assert got == [True]

    async def run() -> None:
        lim = AsyncInitiationLimiter(1, "BLOCK", max_wait_ms)
        assert await lim.acquire()
        waiter = asyncio.ensure_future(lim.acquire())
        await asyncio.sleep(0.02)
        await lim.release()
        assert await asyncio.wait_for(waiter, 5)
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
            await lim.acquire("publish_message")
        probes.append("rejected")

    async def invoke() -> str:
        seen.append(lim.in_flight)
        if len(seen) < 3:
            raise _retryable()
        return "ok"

    async def run() -> None:
        got = await call_with_retry_async(
            invoke, 5, _ProbingClock(aprobe=probe), SeededRandom(1),
            initiating="create_process_instance", initiation_limiter=lim,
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
        await entered.wait()
        assert lim.in_flight == 1
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert lim.in_flight == 0
        assert await lim.acquire("create_process_instance") is True
        assert lim.in_flight == 1

    asyncio.run(run())


class _FakeElapsed:
    """Stands in for ``monotonic_elapsed_since``: a time source the test advances."""

    def __init__(self) -> None:
        self.now = 0.0
        self.parked: dict[str, threading.Event] = {}

    def __call__(self, start: float | None = None) -> float:
        if start is None:
            name = threading.current_thread().name
            if (task := _current_task_name()) is not None:
                name = task
            self.parked.setdefault(name, threading.Event()).set()
            return self.now
        return self.now - start


def _current_task_name() -> str | None:
    try:
        task = asyncio.current_task()
    except RuntimeError:
        return None
    return task.get_name() if task is not None else None


def test_sync_block_expired_waiter_rejects_while_later_waiter_is_admitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from camunda_orchestration_sdk.runtime import initiation_limiter as mod

    fake = _FakeElapsed()
    monkeypatch.setattr(mod, "monotonic_elapsed_since", fake)
    lim = SyncInitiationLimiter(1, "BLOCK", 1000)
    peak: list[int] = []
    assert lim.acquire("holder")
    results: dict[str, object] = {}

    def waiter(name: str) -> None:
        try:
            results[name] = lim.acquire(name)
        except InitiationLimitError as exc:
            results[name] = exc
        peak.append(lim.in_flight)

    def nudge() -> None:
        # Holding the condition's lock guarantees every parked waiter is in wait().
        with lim._cond:
            lim._cond.notify_all()

    a = threading.Thread(target=waiter, args=("A",), name="A")
    a.start()
    assert fake.parked.setdefault("A", threading.Event()).wait(5)
    fake.now = 0.9  # B starts 900 ms after A, so its deadline is later
    b = threading.Thread(target=waiter, args=("B",), name="B")
    b.start()
    assert fake.parked.setdefault("B", threading.Event()).wait(5)
    nudge()

    fake.now = 1.0  # A's budget is spent; B has waited only 100 ms
    nudge()
    a.join(5)
    assert not a.is_alive()
    assert isinstance(results["A"], InitiationLimitError)
    assert b.is_alive() and "B" not in results
    assert lim.in_flight == 1

    lim.release()
    b.join(5)
    assert results["B"] is True
    assert lim.in_flight == 1
    assert max(peak) <= 1


def test_async_block_expired_waiter_rejects_while_later_waiter_is_admitted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from camunda_orchestration_sdk.runtime import initiation_limiter as mod

    fake = _FakeElapsed()
    monkeypatch.setattr(mod, "monotonic_elapsed_since", fake)

    async def settle(n: int) -> None:
        for _ in range(50):
            if len(lim._waiters) == n:
                return
            await asyncio.sleep(0)
        raise AssertionError(f"expected {n} parked waiters, got {len(lim._waiters)}")

    def nudge() -> None:
        for fut in list(lim._waiters):
            if not fut.done():
                fut.set_result(None)

    lim = AsyncInitiationLimiter(1, "BLOCK", 1000)

    async def run() -> None:
        assert await lim.acquire("holder")
        a = asyncio.create_task(lim.acquire("A"), name="A")
        await settle(1)
        fake.now = 0.9
        b = asyncio.create_task(lim.acquire("B"), name="B")
        await settle(2)

        fake.now = 1.0
        nudge()
        with pytest.raises(InitiationLimitError):
            await a
        await settle(1)
        assert not b.done()
        assert lim.in_flight == 1

        await lim.release()
        assert await asyncio.wait_for(b, 5) is True
        assert lim.in_flight == 1

    asyncio.run(run())
