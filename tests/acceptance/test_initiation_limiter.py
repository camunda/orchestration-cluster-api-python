"""Initiation limiter (issue #707): CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT / OVERFLOW / MAX_WAIT_MS."""

from __future__ import annotations

import asyncio
import inspect
import threading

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
