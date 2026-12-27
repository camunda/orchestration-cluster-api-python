"""Regression guard: the async client must not collapse under concurrency.

httpcore's connection pool queues every request that cannot get a connection and
rescans the whole queue on each state change, so with many more concurrent calls
than pooled connections its cost grows quadratically and throughput collapses
(https://github.com/camunda/orchestration-cluster-api-python/issues/642).

The SDK bounds in-flight calls to the pool's wire capacity before they reach
httpx. These tests cover the defect class on a real local HTTP/1.1 server:
1,000 concurrent calls must all complete without any request ever queueing inside
httpcore's connection pool (deterministic; throughput is only an opt-in,
non-gating benchmark), admitted in-flight requests must never exceed the pool size, and the overflow
policy and timing split must behave as configured.
"""

from __future__ import annotations

import asyncio
import collections
import json
import threading
import time
from collections.abc import Iterator
from typing import Any, Literal, cast

import httpx
import pytest

LATENCY_S = 0.005

_RESULT = json.dumps(
    {
        "processDefinitionId": "p",
        "processDefinitionVersion": 1,
        "tenantId": "<default>",
        "variables": {},
        "processDefinitionKey": "2251799813685249",
        "processInstanceKey": "2251799813685250",
        "tags": [],
        "businessId": None,
    }
).encode()


class _Server:
    """Minimal keep-alive HTTP/1.1 server with fixed latency, on its own loop thread."""

    def __init__(self) -> None:
        self.in_flight = 0
        self.max_in_flight = 0
        self.port = 0
        self._loop = asyncio.new_event_loop()
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._server: asyncio.base_events.Server | None = None
        self._handlers: set[asyncio.Task[None]] = set()

    def __enter__(self) -> _Server:
        self._thread.start()
        self._ready.wait(10)
        return self

    def __exit__(self, *_: Any) -> None:
        asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop).result(10)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(10)
        assert not self._thread.is_alive(), "server thread did not stop"
        self._loop.close()

    async def _shutdown(self) -> None:
        """Close the listener, then cancel and await every connection handler."""
        if self._server is not None:
            self._server.close()
        handlers = list(self._handlers)
        for task in handlers:
            task.cancel()
        await asyncio.gather(*handlers, return_exceptions=True)
        if self._server is not None:
            await self._server.wait_closed()

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        server = self._loop.run_until_complete(
            asyncio.start_server(self._handle, "127.0.0.1", 0, backlog=4096)
        )
        self._server = server
        self.port = server.sockets[0].getsockname()[1]
        self._ready.set()
        self._loop.run_forever()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        task = asyncio.current_task()
        assert task is not None
        self._handlers.add(task)
        task.add_done_callback(self._handlers.discard)
        try:
            while True:
                head = await reader.readuntil(b"\r\n\r\n")
                length = 0
                for line in head.split(b"\r\n"):
                    if line.lower().startswith(b"content-length:"):
                        length = int(line.split(b":", 1)[1])
                if length:
                    await reader.readexactly(length)
                self.in_flight += 1
                self.max_in_flight = max(self.max_in_flight, self.in_flight)
                await asyncio.sleep(LATENCY_S)
                self.in_flight -= 1
                writer.write(
                    b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                    + f"Content-Length: {len(_RESULT)}\r\n\r\n".encode()
                    + _RESULT
                )
                await writer.drain()
        except (asyncio.IncompleteReadError, ConnectionError):
            pass
        finally:
            writer.close()


@pytest.fixture
def server() -> Iterator[_Server]:
    with _Server() as s:
        yield s


def _client(port: int, *, sdk_default_wait: bool = False, **config: str) -> Any:
    from camunda_orchestration_sdk import CamundaAsyncClient

    configuration: dict[str, Any] = {
        "CAMUNDA_REST_ADDRESS": f"http://127.0.0.1:{port}/v2",
        "CAMUNDA_AUTH_STRATEGY": "NONE",
        "CAMUNDA_SDK_BACKPRESSURE_PROFILE": "LEGACY",
        # These tests measure throughput shape, not the admission deadline. On a
        # loaded runner 1,000 queued calls can exceed the 5 s default, which is a
        # test-timing race, so the deadline here is a generous safety net only.
        # Tests of the deadline itself override this via **config.
        "CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS": "120000",
        **config,
    }
    if sdk_default_wait:
        configuration.pop("CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS")
    return CamundaAsyncClient(configuration=cast(Any, configuration))


def _creation() -> Any:
    from camunda_orchestration_sdk import ProcessCreationById, ProcessDefinitionId

    return ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))


async def _rate(client: Any, n: int) -> float:
    start = time.perf_counter()
    await asyncio.gather(*(client.create_process_instance(data=_creation()) for _ in range(n)))
    return n / (time.perf_counter() - start)


class _CountingTransport(httpx.AsyncBaseTransport):
    """Fake transport that records the peak number of concurrent requests.

    It exposes no httpcore pool, so admission falls back to ``limits``. Each
    request yields to the loop several times, so every unbounded caller gets to
    enter before any finishes: the peak is deterministic, not timing-dependent.
    """

    def __init__(self) -> None:
        self.in_flight = 0
        self.max_in_flight = 0
        self.completed = 0

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            for _ in range(5):
                await asyncio.sleep(0)
        finally:
            self.in_flight -= 1
        self.completed += 1
        return httpx.Response(
            200, headers={"Content-Type": "application/json"}, content=_RESULT
        )


N_CONCURRENT = 1000
POOL_CAPACITY = 8


def test_concurrent_calls_never_exceed_pool_capacity() -> None:
    """Deterministic guard for #642: 1,000 concurrent calls all complete while
    the transport never sees more than the pool's capacity in flight."""
    from camunda_orchestration_sdk import CamundaAsyncClient

    transport = _CountingTransport()

    async def run() -> list[Any]:
        async with CamundaAsyncClient(
            configuration=cast(
                Any,
                {
                    "CAMUNDA_REST_ADDRESS": "http://127.0.0.1:1/v2",
                    "CAMUNDA_AUTH_STRATEGY": "NONE",
                    "CAMUNDA_SDK_BACKPRESSURE_PROFILE": "LEGACY",
                    "CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS": "120000",
                },
            ),
            httpx_args={
                "transport": transport,
                "limits": httpx.Limits(max_connections=POOL_CAPACITY),
            },
        ) as client:
            admission = client._pool_admission
            assert admission is not None and admission.capacity == POOL_CAPACITY
            results = await asyncio.gather(
                *(client.create_process_instance(data=_creation()) for _ in range(N_CONCURRENT)),
                return_exceptions=True,
            )
            assert admission.in_flight == 0 and admission.waiting == 0
            return results

    results = asyncio.run(run())
    errors = [r for r in results if isinstance(r, BaseException)]
    assert errors == []
    assert transport.completed == N_CONCURRENT
    assert transport.max_in_flight <= POOL_CAPACITY


class _QueueProbe:
    """Records the peak number of requests waiting inside httpcore's pool.

    httpcore marks a request queued until ``_assign_requests_to_connections``
    hands it a connection; sampling right after every assignment gives the
    deterministic queue depth the #642 collapse is driven by.
    """

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        import httpcore

        self.peak_queued = 0
        original = httpcore.AsyncConnectionPool._assign_requests_to_connections
        probe = self

        def assign(pool: Any) -> Any:
            closing = original(pool)
            queued = sum(1 for r in pool._requests if r.is_queued())
            probe.peak_queued = max(probe.peak_queued, queued)
            return closing

        monkeypatch.setattr(httpcore.AsyncConnectionPool, "_assign_requests_to_connections", assign)


def test_no_request_waits_inside_httpcore_pool(
    server: _Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Deterministic guard for #642 on a real httpcore pool: 1,000 concurrent calls
    never queue inside httpcore; the SDK admission absorbs the overflow."""
    probe = _QueueProbe(monkeypatch)
    peak_waiting = 0

    async def run() -> list[Any]:
        nonlocal peak_waiting
        async with _client(server.port, CAMUNDA_HTTP_MAX_CONNECTIONS=str(POOL_CAPACITY)) as client:
            admission = client._pool_admission
            assert admission.capacity == POOL_CAPACITY
            calls = asyncio.gather(
                *(client.create_process_instance(data=_creation()) for _ in range(N_CONCURRENT)),
                return_exceptions=True,
            )
            while not calls.done():
                peak_waiting = max(peak_waiting, admission.waiting)
                await asyncio.sleep(0)
            return await calls

    results = asyncio.run(run())
    assert [r for r in results if isinstance(r, BaseException)] == []
    assert probe.peak_queued == 0
    assert peak_waiting > 0, "admission did not absorb the overflow"


def test_httpcore_pool_queues_without_admission(
    server: _Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Red check: the same load with no admission bound queues inside httpcore,
    so the assertion above detects a disabled bound."""
    probe = _QueueProbe(monkeypatch)

    async def run() -> None:
        async with httpx.AsyncClient(
            base_url=f"http://127.0.0.1:{server.port}",
            limits=httpx.Limits(max_connections=POOL_CAPACITY),
            timeout=120,
        ) as client:
            responses = await asyncio.gather(
                *(client.post("/v2/process-instances", json={}) for _ in range(N_CONCURRENT))
            )
            assert all(r.status_code == 200 for r in responses)

    asyncio.run(run())
    assert probe.peak_queued > 0


def test_unbounded_transport_exceeds_capacity_without_admission() -> None:
    """Red check: the same load without admission overruns the pool capacity,
    so the assertion above can detect a disabled bound."""
    transport = _CountingTransport()

    async def run() -> None:
        async with httpx.AsyncClient(transport=transport, base_url="http://x") as client:
            await asyncio.gather(*(client.post("/v2/process-instances") for _ in range(N_CONCURRENT)))

    asyncio.run(run())
    assert transport.completed == N_CONCURRENT
    assert transport.max_in_flight > POOL_CAPACITY


@pytest.mark.skipif(
    not __import__("os").environ.get("CAMUNDA_PERF"),
    reason="non-gating benchmark; set CAMUNDA_PERF=1 to run",
)
def test_throughput_benchmark(server: _Server) -> None:
    """Non-gating benchmark: reports throughput at 200 vs 1,000 concurrent."""

    async def run() -> tuple[float, float]:
        async with _client(server.port) as client:
            await _rate(client, 100)
            at_200 = max([await _rate(client, 200) for _ in range(3)])
            at_1000 = max([await _rate(client, 1000) for _ in range(3)])
            return at_200, at_1000

    at_200, at_1000 = asyncio.run(run())
    print(f"throughput: {at_200:.0f}/s at 200, {at_1000:.0f}/s at 1,000 concurrent")


def test_in_flight_never_exceeds_pool_capacity(server: _Server) -> None:
    async def run() -> None:
        async with _client(server.port, CAMUNDA_HTTP_MAX_CONNECTIONS="8") as client:
            await _rate(client, 200)
            assert client._pool_admission.capacity == 8
            assert client._pool_admission.in_flight == 0

    asyncio.run(run())
    assert server.max_in_flight <= 8


def test_fail_fast_overflow_raises_pool_overflow_error(server: _Server) -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import PoolOverflowError

    async def run() -> list[Any]:
        async with _client(
            server.port,
            CAMUNDA_HTTP_MAX_CONNECTIONS="2",
            CAMUNDA_HTTP_POOL_OVERFLOW="FAIL_FAST",
            CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS="1",
        ) as client:
            return await asyncio.gather(
                *(client.create_process_instance(data=_creation()) for _ in range(10)),
                return_exceptions=True,
            )

    results = asyncio.run(run())
    overflowed = [r for r in results if isinstance(r, PoolOverflowError)]
    assert len(overflowed) == 8
    assert all(isinstance(r, httpx.PoolTimeout) for r in overflowed)


def test_wait_overflow_times_out_at_the_configured_deadline(server: _Server) -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission, PoolOverflowError

    async def run() -> None:
        admission = AsyncPoolAdmission(1, overflow="WAIT", wait_timeout_s=0.01)
        await admission.acquire()
        with pytest.raises(PoolOverflowError):
            await admission.acquire()
        assert admission.waiting == 0
        admission.release()
        await admission.acquire()

    asyncio.run(run())


def test_responses_report_queued_ms_separately_from_server_ms(server: _Server) -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import TIMING_EXTENSION, CallTiming

    timings: list[CallTiming] = []

    async def record(response: httpx.Response) -> None:
        timings.append(response.extensions[TIMING_EXTENSION])

    async def run() -> None:
        from camunda_orchestration_sdk import CamundaAsyncClient

        async with CamundaAsyncClient(
            configuration={
                "CAMUNDA_REST_ADDRESS": f"http://127.0.0.1:{server.port}/v2",
                "CAMUNDA_AUTH_STRATEGY": "NONE",
                "CAMUNDA_HTTP_MAX_CONNECTIONS": "1",
            },
            httpx_args={"event_hooks": {"response": [record]}},
        ) as client:
            await _rate(client, 4)

    asyncio.run(run())
    assert len(timings) == 4
    assert all(t.server_ms >= LATENCY_S * 1000 * 0.5 for t in timings)
    # With one connection, later calls wait for the earlier ones.
    assert max(t.queued_ms for t in timings) >= LATENCY_S * 1000


def test_fail_fast_overflow_is_not_retried_with_default_budget(server: _Server) -> None:
    """Admission rejections must not be retried (default retry budget, both paths)."""
    from camunda_orchestration_sdk.runtime.http_retry import is_not_applied
    from camunda_orchestration_sdk.runtime.job_worker import classify_job_command_error
    from camunda_orchestration_sdk.runtime.pool_admission import PoolOverflowError

    err = PoolOverflowError("full")
    assert not is_not_applied(err)
    assert classify_job_command_error(err) != "retry"

    async def run() -> tuple[list[Any], float]:
        async with _client(
            server.port,
            CAMUNDA_HTTP_MAX_CONNECTIONS="1",
            CAMUNDA_HTTP_POOL_OVERFLOW="FAIL_FAST",
        ) as client:
            start = time.perf_counter()
            results = await asyncio.gather(
                *(client.create_process_instance(data=_creation()) for _ in range(5)),
                return_exceptions=True,
            )
            return results, time.perf_counter() - start

    results, _ = asyncio.run(run())
    # With retries the backoff would let some rejected calls succeed later.
    assert sum(isinstance(r, PoolOverflowError) for r in results) == 4


def _installed(httpx_args: dict[str, Any], **kw: Any) -> Any:
    from camunda_orchestration_sdk.runtime.pool_admission import install_pool_admission

    client = httpx.AsyncClient(**httpx_args)
    return install_pool_admission(client, httpx_args, **kw)


def test_http2_capacity_is_not_multiplied_by_streams() -> None:
    pytest.importorskip("h2")
    admission = _installed({"http2": True, "limits": httpx.Limits(max_connections=1)})
    assert admission.capacity == 1


def test_custom_transport_capacity_is_derived_from_its_pool() -> None:
    transport = httpx.AsyncHTTPTransport(limits=httpx.Limits(max_connections=1))
    admission = _installed({"transport": transport})
    assert admission.capacity == 1


def test_mount_capacity_bounds_admission() -> None:
    mounts = {"http://": httpx.AsyncHTTPTransport(limits=httpx.Limits(max_connections=3))}
    admission = _installed({"mounts": mounts})
    assert admission.capacity == 3


def test_unconfigured_timeout_defaults_wait_deadline() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import DEFAULT_POOL_WAIT_TIMEOUT_S

    admission = _installed({"timeout": None}, timeout_configured=False)
    assert admission.wait_timeout_s == DEFAULT_POOL_WAIT_TIMEOUT_S
    explicit = _installed({"timeout": None}, timeout_configured=True)
    assert explicit.wait_timeout_s is None


def test_default_client_wait_deadline_is_bounded(server: _Server) -> None:
    async def run() -> None:
        async with _client(
            server.port, sdk_default_wait=True, CAMUNDA_HTTP_MAX_CONNECTIONS="1"
        ) as client:
            assert client._pool_admission.wait_timeout_s is not None

    asyncio.run(run())


def test_wrapped_transport_forwards_lifecycle_hooks() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import AdmittedTransport, AsyncPoolAdmission

    events: list[str] = []

    class Inner(httpx.AsyncBaseTransport):
        async def __aenter__(self) -> "Inner":
            events.append("enter")
            return self

        async def __aexit__(
            self,
            exc_type: type[BaseException] | None = None,
            exc_value: BaseException | None = None,
            traceback: Any = None,
        ) -> None:
            events.append("exit")

        async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
            return httpx.Response(200)

    async def run() -> None:
        async with AdmittedTransport(Inner(), AsyncPoolAdmission(1)):
            pass

    asyncio.run(run())
    assert events == ["enter", "exit"]


# Caller deadlines (e.g. ConsistencyOptions.wait_up_to_ms) must bound the admission
# wait: a saturated pool must never let a call be sent after its budget ran out.


def _saturated(wait_timeout_s: float | None) -> Any:
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    admission = AsyncPoolAdmission(1, wait_timeout_s=wait_timeout_s)
    admission._semaphore.set_limit(0)  # pool full, nothing releases
    return admission


@pytest.mark.parametrize("policy_timeout_s", [None, 10.0])
def test_admission_wait_is_bounded_by_caller_deadline(policy_timeout_s: float | None) -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        admission_deadline,
    )

    async def run() -> float:
        admission = _saturated(policy_timeout_s)
        start = time.monotonic()
        with admission_deadline(0.05):
            with pytest.raises(AdmissionDeadlineExceeded):
                await admission.acquire()
        assert admission.waiting == 0 and admission.in_flight == 0
        return time.monotonic() - start

    # Generous upper bound is a safety net against runner load, not the assertion
    # itself: without the fix the wait is unbounded (None) or 10s.
    assert asyncio.run(run()) < 2.0


def test_expired_caller_deadline_is_rechecked_before_sending() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        AsyncPoolAdmission,
        admission_deadline,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(4)  # free capacity
        with admission_deadline(0.0):
            with pytest.raises(AdmissionDeadlineExceeded):
                await admission.acquire()
        assert admission.in_flight == 0

    asyncio.run(run())


def test_permit_acquired_after_caller_deadline_is_returned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A permit released before expiry but resumed after it must not be used."""
    from camunda_orchestration_sdk.runtime import pool_admission
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        AsyncPoolAdmission,
        admission_deadline,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(1)
        await admission.acquire()  # saturate
        real_now = pool_admission.live_clock.now
        late = {"on": False}

        def now() -> float:
            return real_now() + (3600.0 if late["on"] else 0.0)

        monkeypatch.setattr(pool_admission.live_clock, "now", now)
        with admission_deadline(30.0):
            waiter = asyncio.ensure_future(admission.acquire())
            await asyncio.sleep(0)
            assert admission.waiting == 1
            admission.release()  # released before expiry...
            late["on"] = True  # ...but the waiter resumes after it
            with pytest.raises(AdmissionDeadlineExceeded):
                await waiter
        assert admission.in_flight == 0 and admission.waiting == 0
        assert not admission._semaphore.locked()  # permit was handed back

    asyncio.run(run())


def test_permit_acquired_after_wait_deadline_is_returned(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A queued acquisition that completes only after the WAIT deadline (the event
    loop resumed the waiter late) must release the permit and time out, not send."""
    from camunda_orchestration_sdk.runtime import pool_admission
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        AsyncPoolAdmission,
        PoolOverflowError,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(1, wait_timeout_s=30.0)
        await admission.acquire()  # saturate
        real_now = pool_admission.live_clock.now
        late = {"on": False}

        def now() -> float:
            return real_now() + (3600.0 if late["on"] else 0.0)

        monkeypatch.setattr(pool_admission.live_clock, "now", now)
        waiter = asyncio.ensure_future(admission.acquire())
        await asyncio.sleep(0)
        assert admission.waiting == 1
        admission.release()  # released before the WAIT deadline...
        late["on"] = True  # ...but the loop resumes the waiter after it
        with pytest.raises(PoolOverflowError) as info:
            await waiter
        assert not isinstance(info.value, AdmissionDeadlineExceeded)
        assert admission.in_flight == 0 and admission.waiting == 0
        assert not admission._semaphore.locked()  # permit was handed back

    asyncio.run(run())


def test_policy_timeout_still_wins_when_shorter_than_caller_deadline() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        PoolOverflowError,
        admission_deadline,
    )

    async def run() -> None:
        admission = _saturated(0.02)
        with admission_deadline(30.0):
            with pytest.raises(PoolOverflowError) as info:
                await admission.acquire()
        assert not isinstance(info.value, AdmissionDeadlineExceeded)

    asyncio.run(run())


def test_eventual_poll_times_out_instead_of_sending_past_its_deadline() -> None:
    from camunda_orchestration_sdk.runtime.eventual import (
        ConsistencyOptions,
        EventualConsistencyTimeoutError,
        eventual_poll_async,
    )

    admission = _saturated(None)
    sent: list[bool] = []

    async def invoke() -> dict[str, Any]:
        await admission.acquire()
        sent.append(True)
        return {"ok": True}

    async def run() -> None:
        with pytest.raises(EventualConsistencyTimeoutError):
            await asyncio.wait_for(
                eventual_poll_async(
                    "getThing", True, invoke, ConsistencyOptions(wait_up_to_ms=50)
                ),
                timeout=5.0,  # safety net only; the poller must stop at ~50 ms
            )

    asyncio.run(run())
    assert sent == []


def test_caller_deadline_follows_the_injected_clock() -> None:
    """A queued request whose deadline expires on an injected clock is never sent.

    The consistency poller measures its budget on its injected clock (ManualClock,
    EngineClock); admission must expire on that same clock, not on wall time.
    """
    from camunda_orchestration_sdk.runtime.clock import ManualClock
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        AsyncPoolAdmission,
        admission_deadline,
    )

    async def run() -> None:
        clock = ManualClock(start=1000.0, auto_advance=False)
        admission = AsyncPoolAdmission(1, wait_timeout_s=None)
        await admission.acquire()  # saturate
        with admission_deadline(1.0, clock=clock):
            waiter = asyncio.ensure_future(admission.acquire())
            for _ in range(3):
                await asyncio.sleep(0)
            assert admission.waiting == 1
            await clock.advance(2.0)  # budget spent on the injected clock
            done, _ = await asyncio.wait({waiter}, timeout=2.0)
            assert done, "queued request still waiting after its injected-clock deadline"
            with pytest.raises(AdmissionDeadlineExceeded):
                await waiter
        assert admission.waiting == 0 and admission.in_flight == 1

    asyncio.run(run())


def test_expired_injected_clock_deadline_is_rechecked_after_resume() -> None:
    from camunda_orchestration_sdk.runtime.clock import ManualClock
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmissionDeadlineExceeded,
        AsyncPoolAdmission,
        admission_deadline,
    )

    async def run() -> None:
        clock = ManualClock(start=1000.0, auto_advance=False)
        admission = AsyncPoolAdmission(1, wait_timeout_s=None)
        await admission.acquire()
        with admission_deadline(30.0, clock=clock):
            waiter = asyncio.ensure_future(admission.acquire())
            await asyncio.sleep(0)
            admission.release()
            clock.advance_sync(3600.0)
            with pytest.raises(AdmissionDeadlineExceeded):
                await waiter
        assert admission.in_flight == 0
        assert not admission._semaphore.locked()

    asyncio.run(run())


@pytest.mark.parametrize(
    ("initial_s", "new_s"),
    [(10.0, 0.05), (0.05, 10.0), (0.05, None)],
)
def test_with_timeout_bounds_saturated_admission(
    initial_s: float, new_s: float | None
) -> None:
    """``client.with_timeout()`` bounds pool admission too: a saturated call waits at
    most min(initial admission deadline, new timeout), never past the effective one."""

    from camunda_orchestration_sdk.client import Client
    from camunda_orchestration_sdk.runtime.pool_admission import (
        PoolOverflowError,
        install_pool_admission,
    )

    async def run() -> float:
        client = Client(base_url="http://localhost", timeout=httpx.Timeout(initial_s))
        async_client = client.get_async_httpx_client()
        admission = install_pool_admission(async_client, {})
        assert admission is not None and admission.wait_timeout_s == initial_s
        admission._semaphore.set_limit(0)  # pool full, nothing releases
        client.with_timeout(httpx.Timeout(new_s))
        request = async_client.build_request("GET", "/v2/topology")
        start = time.monotonic()
        with pytest.raises(PoolOverflowError):
            await admission.acquire(request)
        assert admission.waiting == 0 and admission.in_flight == 0
        await async_client.aclose()
        return time.monotonic() - start

    # Safety-net bound against runner load: without the fix the first case waits 10s.
    assert asyncio.run(run()) < 2.0


# A cancelled waiter must never leak a permit, and an injected clock must never be
# advanced by the admission wait itself.


@pytest.mark.parametrize("injected", [False, True])
def test_cancelled_waiter_returns_a_permit_it_already_acquired(injected: bool) -> None:
    from camunda_orchestration_sdk.runtime.clock import ManualClock
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        admission_deadline,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(1, wait_timeout_s=10.0)
        await admission.acquire()  # saturate
        clock = ManualClock(start=0.0, auto_advance=False) if injected else None
        with admission_deadline(30.0, clock=clock):
            waiter = asyncio.ensure_future(admission.acquire())
            for _ in range(3):
                await asyncio.sleep(0)
            assert admission.waiting == 1
            admission.release()  # the waiter's acquisition completes...
            await asyncio.sleep(0)
            waiter.cancel()  # ...but the waiter is cancelled before it resumes
            with pytest.raises(asyncio.CancelledError):
                await waiter
        assert admission.in_flight == 0 and admission.waiting == 0
        assert not admission._semaphore.locked(), "cancelled waiter leaked its permit"
        await asyncio.wait_for(admission.acquire(), 1.0)  # full capacity is back

    asyncio.run(run())


def test_injected_clock_deadline_waits_for_capacity_without_advancing_time() -> None:
    from camunda_orchestration_sdk.runtime.clock import ManualClock
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        admission_deadline,
    )

    async def run() -> None:
        clock = ManualClock(start=1000.0)  # default auto_advance=True
        admission = AsyncPoolAdmission(1, wait_timeout_s=None)
        await admission.acquire()  # saturate
        with admission_deadline(5.0, clock=clock):
            waiter = asyncio.ensure_future(admission.acquire())
            await asyncio.sleep(0.05)  # capacity frees up within the budget
            assert not waiter.done(), "admission expired its budget instead of waiting"
            admission.release()
            await asyncio.wait_for(waiter, 2.0)
        assert admission.in_flight == 1
        assert clock.now() == 1000.0 and clock.sleeps == (), "admission advanced the clock"

    asyncio.run(run())


@pytest.mark.parametrize("wait_timeout_s", [None, 30.0])
def test_failed_queued_acquisition_raises_instead_of_admitting(
    wait_timeout_s: float | None,
) -> None:
    """A queued acquisition that fails (e.g. a semaphore bound to another event
    loop raises ``RuntimeError``) must propagate, not count as an admission."""

    from camunda_orchestration_sdk.runtime.pool_admission import _AdmissionGate, _Ticket

    class _BrokenSemaphore(_AdmissionGate):
        def locked(self, lane: object = None) -> bool:
            return True

        async def acquire(self, ticket: _Ticket | None = None) -> Literal[True]:
            await asyncio.sleep(0)
            raise RuntimeError("bound to a different event loop")

    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def scenario() -> None:
        admission = AsyncPoolAdmission(1, wait_timeout_s=wait_timeout_s)
        admission._semaphore = _BrokenSemaphore(1)
        with pytest.raises(RuntimeError, match="different event loop"):
            await admission.acquire()
        assert admission.in_flight == 0
        assert admission.waiting == 0

    asyncio.run(scenario())


@pytest.mark.asyncio
async def test_abandon_propagates_caller_cancellation() -> None:
    """Cancelling a caller while it drains an abandoned acquisition must raise
    CancelledError, not be swallowed (and later surface as a pool overflow)."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    release = asyncio.Event()

    async def stubborn() -> Literal[True]:
        while True:
            try:
                await release.wait()
                return True
            except asyncio.CancelledError:
                continue  # ignore cancellation until released

    acquire = asyncio.ensure_future(stubborn())
    admission = AsyncPoolAdmission(1)
    await admission.acquire()  # stands in for the permit `stubborn` ends up holding
    caller = asyncio.ensure_future(admission._abandon(acquire))  # pyright: ignore[reportPrivateUsage]
    try:
        await asyncio.sleep(0.01)
        caller.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(caller, timeout=5)
    finally:
        release.set()
        await asyncio.wait_for(acquire, timeout=5)
    await asyncio.sleep(0)  # run the done callback
    # The acquisition settled after its caller left: its permit is handed back.
    assert admission._semaphore._value == 1  # pyright: ignore[reportPrivateUsage]


# Released slots go to the oldest waiter: a newer call must never take a slot
# freed for a call that was already queued (otherwise older calls can miss their
# deadlines while newer ones overtake them).


@pytest.mark.parametrize("wait_timeout_s", [None, 30.0])
@pytest.mark.parametrize("stdlib_semaphore", ["current", "py310"])
def test_released_slots_are_handed_to_the_oldest_waiter(
    wait_timeout_s: float | None,
    stdlib_semaphore: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """FIFO must not depend on the interpreter's ``asyncio.Semaphore``: on Python
    3.10 a release only bumps the counter, so a newer caller that runs before the
    woken waiter takes the slot, and the waiter re-queues at the back."""
    if stdlib_semaphore == "py310":
        monkeypatch.setattr(asyncio, "Semaphore", _Py310Semaphore)
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def scenario() -> list[str]:
        admission = AsyncPoolAdmission(2, wait_timeout_s=wait_timeout_s)
        await admission.acquire()
        await admission.acquire()  # saturate
        order: list[str] = []

        async def call(name: str) -> None:
            await admission.acquire()
            order.append(name)

        tasks = [asyncio.ensure_future(call(f"old{i}")) for i in range(4)]
        for _ in range(5):
            await asyncio.sleep(0)
        assert admission.waiting == 4
        for i in range(4):
            admission.release()
            # A newer call arrives right after the release, before the queued
            # waiter has resumed.
            tasks.append(asyncio.ensure_future(call(f"new{i}")))
            await asyncio.sleep(0)
        for _ in range(4):
            await asyncio.wait_for(asyncio.shield(asyncio.sleep(0.01)), 1.0)
            admission.release()
        await asyncio.wait_for(asyncio.gather(*tasks), 2.0)
        return order

    order = asyncio.run(scenario())
    assert order[:4] == ["old0", "old1", "old2", "old3"], order
    assert sorted(order[4:]) == ["new0", "new1", "new2", "new3"], order


class _Py310Semaphore:
    """``asyncio.Semaphore`` as shipped in Python 3.10 (not FIFO under contention)."""

    def __init__(self, value: int = 1) -> None:
        self._value = value
        self._waiters: collections.deque[asyncio.Future[None]] = collections.deque()

    def locked(self) -> bool:
        return self._value == 0

    async def acquire(self) -> Literal[True]:
        while self._value <= 0:
            fut: asyncio.Future[None] = asyncio.get_running_loop().create_future()
            self._waiters.append(fut)
            try:
                await fut
            finally:
                self._waiters.remove(fut)
        self._value -= 1
        return True

    def release(self) -> None:
        self._value += 1
        for fut in self._waiters:
            if not fut.done():
                fut.set_result(None)
                return


def test_fifo_permit_handoff_does_not_rescan_the_queue() -> None:
    """A handed-off waiter must not scan the queue again (O(N^2) drain)."""
    from camunda_orchestration_sdk.runtime.pool_admission import _FifoPermits

    removals = 0

    class _CountingDeque(collections.deque):  # type: ignore[type-arg]
        def remove(self, value: Any) -> None:
            nonlocal removals
            removals += 1
            super().remove(value)

    async def main() -> None:
        permits = _FifoPermits(1)
        permits._waiters = _CountingDeque()
        await permits.acquire()
        tasks = [asyncio.create_task(permits.acquire()) for _ in range(20)]
        await asyncio.sleep(0)
        for task in tasks:
            permits.release()
            await task

    asyncio.run(main())
    assert removals == 0


_COPY_METHODS: list[tuple[str, Any]] = [
    ("with_timeout", httpx.Timeout(30.0)),
    ("with_headers", {"X-Test": "1"}),
    ("with_cookies", {"c": "1"}),
]


@pytest.mark.parametrize(("method", "arg"), _COPY_METHODS)
def test_low_level_client_copies_keep_pool_admission(server: _Server, method: str, arg: Any) -> None:
    """Copies from with_timeout()/with_headers()/with_cookies() must reuse the
    admission-wrapped async httpx client, so FAIL_FAST still bounds them."""
    from camunda_orchestration_sdk.runtime.pool_admission import PoolOverflowError

    async def run() -> list[Any]:
        async with _client(
            server.port,
            CAMUNDA_HTTP_MAX_CONNECTIONS="2",
            CAMUNDA_HTTP_POOL_OVERFLOW="FAIL_FAST",
        ) as client:
            original = client.client.get_async_httpx_client()
            copy = getattr(client.client, method)(arg)
            copied = copy.get_async_httpx_client()
            assert copied is original
            return await asyncio.gather(
                *(copied.post("/process-instances", json={}) for _ in range(10)),
                return_exceptions=True,
            )

    results = asyncio.run(run())
    assert sum(isinstance(r, PoolOverflowError) for r in results) == 8


@pytest.mark.parametrize("cls_name", ["Client", "AuthenticatedClient"])
@pytest.mark.parametrize(("method", "arg"), _COPY_METHODS)
def test_low_level_client_copies_do_not_own_shared_lifecycle(
    cls_name: str, method: str, arg: Any
) -> None:
    """A copy shares the original's async httpx client but not its lifetime:
    entering a copy inside the original's context must not re-enter the
    shared client, and exiting the copy must not close it."""
    import camunda_orchestration_sdk.client as client_mod

    cls = getattr(client_mod, cls_name)
    kwargs: dict[str, Any] = {"base_url": "http://localhost"}
    if cls_name == "AuthenticatedClient":
        kwargs["token"] = "t"

    async def run() -> None:
        original = cls(**kwargs)
        async with original:
            shared = original.get_async_httpx_client()
            copy = getattr(original, method)(arg)
            async with copy:
                assert copy.get_async_httpx_client() is shared
            assert not shared.is_closed
        assert shared.is_closed

    asyncio.run(run())
