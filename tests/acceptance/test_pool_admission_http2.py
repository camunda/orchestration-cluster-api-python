"""Regression guard: pool admission follows negotiated HTTP/2 stream capacity.

httpcore multiplexes every request to one origin over a single HTTP/2 connection
and makes requests beyond the server's ``SETTINGS_MAX_CONCURRENT_STREAMS`` wait on
a per-connection semaphore. Admission bounded only by ``max_connections`` let
those requests through, so they waited inside httpcore: outside ``FAIL_FAST`` and
the ``WAIT`` deadline, and counted in ``server_ms``
(https://github.com/camunda/orchestration-cluster-api-python/issues/652).

These tests run against a real local HTTP/2 (h2c, prior knowledge) server that
allows fewer concurrent streams than the pool's connection capacity.
"""

from __future__ import annotations

import asyncio
import threading
from collections.abc import Iterator
from typing import Any

import httpx
import pytest

h2_config = pytest.importorskip("h2.config")
h2_connection = pytest.importorskip("h2.connection")
h2_events = pytest.importorskip("h2.events")
h2_settings = pytest.importorskip("h2.settings")

LATENCY_S = 0.05
MAX_STREAMS = 2
POOL_CAPACITY = 8


class _H2Server:
    """Minimal h2c server with a stream limit and fixed latency, on its own loop thread."""

    def __init__(self, max_streams: int = MAX_STREAMS, *, hold: bool = False) -> None:
        self.max_streams = max_streams
        #: When set, responses wait for :meth:`release` instead of a fixed latency.
        self.hold = hold
        self._released: asyncio.Event | None = None
        self.in_flight = 0
        self.max_in_flight = 0
        self.port = 0
        self._loop = asyncio.new_event_loop()
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._server: asyncio.base_events.Server | None = None
        self._tasks: set[asyncio.Task[Any]] = set()

    def __enter__(self) -> _H2Server:
        self._thread.start()
        self._ready.wait(10)
        return self

    def hold_next(self) -> None:
        """Hold responses again until the next :meth:`release`."""
        done = threading.Event()

        def clear() -> None:
            assert self._released is not None
            self._released.clear()
            done.set()

        self._loop.call_soon_threadsafe(clear)
        assert done.wait(10)

    def release(self) -> None:
        """Let every held (and future) response through."""
        self._loop.call_soon_threadsafe(self._release_now)

    def _release_now(self) -> None:
        assert self._released is not None
        self._released.set()

    def __exit__(self, *_: Any) -> None:
        asyncio.run_coroutine_threadsafe(self._shutdown(), self._loop).result(10)
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(10)
        assert not self._thread.is_alive(), "server thread did not stop"
        self._loop.close()

    async def _shutdown(self) -> None:
        if self._server is not None:
            self._server.close()
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if self._server is not None:
            await self._server.wait_closed()

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._released = asyncio.Event()
        server = self._loop.run_until_complete(
            asyncio.start_server(self._handle, "127.0.0.1", 0)
        )
        self._server = server
        self.port = server.sockets[0].getsockname()[1]
        self._ready.set()
        self._loop.run_forever()

    def _track(self, coro: Any) -> None:
        task = asyncio.ensure_future(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        task = asyncio.current_task()
        assert task is not None
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        conn = h2_connection.H2Connection(
            config=h2_config.H2Configuration(client_side=False)
        )
        conn.local_settings = h2_settings.Settings(
            client=False,
            initial_values={
                h2_settings.SettingCodes.MAX_CONCURRENT_STREAMS: self.max_streams
            },
        )
        conn.initiate_connection()
        writer.write(conn.data_to_send())
        lock = asyncio.Lock()

        async def respond(stream_id: int) -> None:
            self.in_flight += 1
            self.max_in_flight = max(self.max_in_flight, self.in_flight)
            if self.hold:
                assert self._released is not None
                await self._released.wait()
            else:
                await asyncio.sleep(LATENCY_S)
            self.in_flight -= 1
            async with lock:
                conn.send_headers(
                    stream_id,
                    [(":status", "200"), ("content-type", "application/json")],
                )
                conn.send_data(stream_id, b"{}", end_stream=True)
                writer.write(conn.data_to_send())
                await writer.drain()

        try:
            while True:
                data = await reader.read(65536)
                if not data:
                    break
                for event in conn.receive_data(data):
                    # A request is complete when its stream ends (h2 emits
                    # StreamEnded also for HEADERS carrying END_STREAM).
                    if isinstance(event, h2_events.StreamEnded):
                        self._track(respond(event.stream_id))
                async with lock:
                    writer.write(conn.data_to_send())
                    await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.close()


@pytest.fixture
def server() -> Iterator[_H2Server]:
    with _H2Server() as s:
        yield s


def _admitted_client(**kw: Any) -> tuple[httpx.AsyncClient, Any]:
    from camunda_orchestration_sdk.runtime.pool_admission import install_pool_admission

    httpx_args: dict[str, Any] = {
        "http1": False,
        "http2": True,
        "limits": httpx.Limits(max_connections=POOL_CAPACITY),
    }
    client = httpx.AsyncClient(**httpx_args)
    return client, install_pool_admission(client, httpx_args, **kw)


def test_http2_admission_starts_serialised() -> None:
    _, admission = _admitted_client()
    assert admission.capacity == POOL_CAPACITY
    assert admission.limit == 1


def test_http1_admission_is_not_stream_aware() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import install_pool_admission

    httpx_args: dict[str, Any] = {"limits": httpx.Limits(max_connections=POOL_CAPACITY)}
    admission = install_pool_admission(httpx.AsyncClient(**httpx_args), httpx_args)
    assert admission is not None
    assert admission.limit == POOL_CAPACITY


def test_fail_fast_rejects_beyond_negotiated_streams(server: _H2Server) -> None:
    """Calls beyond the server's stream limit must be rejected by FAIL_FAST,
    not admitted to wait for a stream inside httpcore."""

    from camunda_orchestration_sdk.runtime.pool_admission import PoolOverflowError

    async def run() -> list[Any]:
        client, admission = _admitted_client(overflow="FAIL_FAST")
        async with client:
            url = f"http://127.0.0.1:{server.port}/"
            (await client.get(url)).raise_for_status()
            assert admission.limit == MAX_STREAMS
            return await asyncio.gather(
                *(client.get(url) for _ in range(POOL_CAPACITY)),
                return_exceptions=True,
            )

    results = asyncio.run(run())
    rejected = [r for r in results if isinstance(r, PoolOverflowError)]
    ok = [r for r in results if isinstance(r, httpx.Response)]
    assert len(ok) == MAX_STREAMS
    assert len(rejected) == POOL_CAPACITY - MAX_STREAMS


def test_stream_wait_is_queued_not_server_time() -> None:
    """Under WAIT, calls beyond the stream limit wait in the SDK queue, not inside
    httpcore: while the server holds every response, exactly ``MAX_STREAMS`` calls
    are admitted and the rest are counted as waiting. Responses are gated by an
    explicit event, so the outcome does not depend on scheduling latency."""

    from camunda_orchestration_sdk.runtime.pool_admission import TIMING_EXTENSION

    calls = 6

    async def run(server: _H2Server) -> list[httpx.Response]:
        client, admission = _admitted_client(wait_timeout_ms=60_000)
        async with client:
            url = f"http://127.0.0.1:{server.port}/"
            server.release()
            (await client.get(url)).raise_for_status()
            assert admission.limit == MAX_STREAMS
            server.hold_next()
            tasks = [asyncio.ensure_future(client.get(url)) for _ in range(calls)]
            # Safety net against runner load, not a timing assertion: the state
            # below is reached as soon as the requests are dispatched.
            for _ in range(1000):
                if admission.waiting == calls - MAX_STREAMS and server.in_flight == MAX_STREAMS:
                    break
                await asyncio.sleep(0.01)
            assert admission.in_flight == MAX_STREAMS
            assert admission.waiting == calls - MAX_STREAMS
            server.release()
            responses = await asyncio.gather(*tasks)
            assert admission.in_flight == 0 and admission.waiting == 0
            return responses

    with _H2Server(hold=True) as server:
        responses = asyncio.run(run(server))
        assert server.max_in_flight <= MAX_STREAMS
    assert all(TIMING_EXTENSION in r.extensions for r in responses)


def test_shrinking_limit_withholds_permits_until_in_flight_drains() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        PoolOverflowError,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(4, overflow="FAIL_FAST")
        for _ in range(3):
            await admission.acquire()
        admission.set_limit(2)
        admission.release()
        admission.release()
        # The first release repaid the shrink; the second freed one slot.
        assert admission.in_flight == 1
        await admission.acquire()  # second slot of limit 2
        with pytest.raises(PoolOverflowError):
            await admission.acquire()
        admission.set_limit(4)
        await admission.acquire()
        await admission.acquire()
        assert admission.in_flight == 4

    asyncio.run(run())


# Shrinking must never leave spendable permits above the new limit, whichever way
# a permit comes back: a release that wakes a not-yet-resumed waiter, or a
# cancelled waiter's refund.


def test_shrink_with_woken_waiter_does_not_over_admit() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        PoolOverflowError,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(4, wait_timeout_s=10.0)
        for _ in range(4):
            await admission.acquire()
        waiter = asyncio.ensure_future(admission.acquire())
        await asyncio.sleep(0)
        assert admission.waiting == 1
        for _ in range(4):
            admission.release()  # the first release wakes the waiter
        admission.set_limit(1)  # before the waiter resumes
        await waiter
        assert admission.in_flight == 1
        admission.overflow = "FAIL_FAST"
        with pytest.raises(PoolOverflowError):
            await admission.acquire()

    asyncio.run(run())


def test_cancelled_waiter_refund_respects_shrink() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        PoolOverflowError,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(4, wait_timeout_s=10.0)
        for _ in range(4):
            await admission.acquire()
        waiter = asyncio.ensure_future(admission.acquire())
        await asyncio.sleep(0)
        waiter.cancel()
        admission.release()  # may hand the permit to the cancelled waiter
        admission.set_limit(1)
        with pytest.raises(asyncio.CancelledError):
            await waiter
        assert admission.in_flight == 3
        admission.overflow = "FAIL_FAST"
        with pytest.raises(PoolOverflowError):
            await admission.acquire()
        for _ in range(3):
            admission.release()
        await admission.acquire()
        with pytest.raises(PoolOverflowError):
            await admission.acquire()

    asyncio.run(run())


# Negotiated bounds are per transport and follow the live connections.


class _FakeHTTP2Connection:
    def __init__(self, max_streams: int) -> None:
        self._max_streams = max_streams
        self._max_streams_semaphore = object()


class _FakeHTTP11Connection:
    pass


class _FakePooled:
    def __init__(self, inner: object) -> None:
        self._connection = inner
        self.expired = False

    def is_closed(self) -> bool:
        return False

    def has_expired(self) -> bool:
        return self.expired


class _FakePool:
    def __init__(self) -> None:
        self._connections: list[_FakePooled] = []
        self._max_connections = POOL_CAPACITY
        self._http2 = True


class _FakeTransport(httpx.AsyncBaseTransport):
    """Answers with ``version`` and records the admission limit at dispatch."""

    def __init__(self, version: bytes) -> None:
        self._pool = _FakePool()
        self.version = version
        self.limits_at_dispatch: list[int] = []
        self.admission: Any = None

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        self.limits_at_dispatch.append(self.admission.limit)
        return httpx.Response(200, content=b"{}", extensions={"http_version": self.version})


def _wrapped(version: bytes, admission: Any, stream_aware: bool = True) -> tuple[Any, _FakeTransport]:
    from camunda_orchestration_sdk.runtime.pool_admission import AdmittedTransport

    inner = _FakeTransport(version)
    inner.admission = admission
    return AdmittedTransport(inner, admission, stream_aware=stream_aware), inner


def test_one_mount_cannot_widen_another_mounts_stream_limit() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        h2, h2_inner = _wrapped(b"HTTP/2", admission)
        h1, h1_inner = _wrapped(b"HTTP/1.1", admission)
        wide, wide_inner = _wrapped(b"HTTP/2", admission)
        h2_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(2))]
        h1_inner._pool._connections = [_FakePooled(_FakeHTTP11Connection())]
        wide_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(100))]
        request = httpx.Request("GET", "http://example.com/")
        await wide.handle_async_request(request)
        await h2.handle_async_request(request)
        await h1.handle_async_request(request)
        assert admission.limit == 2, "an HTTP/1.1 mount widened the HTTP/2 limit"
        await wide.handle_async_request(request)
        assert admission.limit == 2, "a higher-limit mount widened the HTTP/2 limit"

    asyncio.run(run())


def test_unaware_mount_does_not_widen_stream_limit() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        mounts = [
            _wrapped(b"HTTP/2", admission),
            _wrapped(b"HTTP/1.1", admission, stream_aware=False),
        ]
        assert len(mounts) == 2 and admission.limit == 1

    asyncio.run(run())


@pytest.mark.parametrize("negotiated", ["http2", "http1"])
def test_replacement_connection_starts_serialised(negotiated: str) -> None:
    """A learned bound dies with its connection: once it closes or expires, the
    next request is admitted conservatively before it reaches the replacement."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        version = b"HTTP/2" if negotiated == "http2" else b"HTTP/1.1"
        transport, inner = _wrapped(version, admission)
        conn = _FakePooled(
            _FakeHTTP2Connection(POOL_CAPACITY)
            if negotiated == "http2"
            else _FakeHTTP11Connection()
        )
        inner._pool._connections = [conn]
        request = httpx.Request("GET", "http://example.com/")
        await transport.handle_async_request(request)
        assert admission.limit == POOL_CAPACITY
        conn.expired = True  # replaced by a connection that has not negotiated
        inner._pool._connections = [conn, _FakePooled(None)]
        inner.version = b"unknown"
        await transport.handle_async_request(request)
        assert inner.limits_at_dispatch[-1] == 1

    asyncio.run(run())


class _FakeOriginPooled(_FakePooled):
    """A pooled connection bound to one origin, like httpcore's."""

    def __init__(self, inner: object, host: str) -> None:
        super().__init__(inner)
        self.host = host

    def can_handle_request(self, origin: Any) -> bool:
        return origin.host == self.host.encode("ascii")


@pytest.mark.parametrize("negotiated", ["http2", "http1"])
def test_new_origin_does_not_inherit_another_origins_bound(negotiated: str) -> None:
    """Origin A's negotiated capacity must not admit B's requests: B starts
    serialised until it negotiates, and B's lower limit then bounds everyone."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        version = b"HTTP/2" if negotiated == "http2" else b"HTTP/1.1"
        transport, inner = _wrapped(version, admission)
        inner._pool._connections = [
            _FakeOriginPooled(
                _FakeHTTP2Connection(8) if negotiated == "http2" else _FakeHTTP11Connection(),
                "a.example.com",
            )
        ]
        await transport.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        assert admission.limit > 1
        inner.version = b"unknown"
        await transport.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert inner.limits_at_dispatch[-1] == 1, "origin B inherited origin A's bound"
        inner._pool._connections.append(
            _FakeOriginPooled(_FakeHTTP2Connection(2), "b.example.com")
        )
        inner.version = b"HTTP/2"
        await transport.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        inner.version = version
        await transport.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        assert admission.limit == 2
        # Once B's connections are gone, B no longer constrains A.
        inner._pool._connections = inner._pool._connections[:1]
        await transport.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        assert admission.limit == (8 if negotiated == "http2" else POOL_CAPACITY)

    asyncio.run(run())


@pytest.mark.parametrize("unused_aware", [True, False])
def test_unused_transport_does_not_pin_limit(unused_aware: bool) -> None:
    """A mount or default transport that never dispatches must not hold the
    shared limit at its initial bound of 1."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        active, inner = _wrapped(b"HTTP/2", admission)
        unused = _wrapped(b"HTTP/2", admission, stream_aware=unused_aware)
        inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(6))]
        await active.handle_async_request(httpx.Request("GET", "http://example.com/"))
        assert unused is not None and admission.limit == 6

    asyncio.run(run())


def test_queued_origin_keeps_its_bound_while_another_origin_dispatches() -> None:
    """A request to origin A must not drop origin B's bound while B still has
    queued or in-flight requests and no pooled connection yet: B's queued
    requests would otherwise be admitted before B negotiates its stream limit."""
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        request_origin,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        transport, inner = _wrapped(b"HTTP/2", admission)
        inner._pool._connections = [
            _FakeOriginPooled(_FakeHTTP2Connection(8), "a.example.com")
        ]
        await transport.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        assert admission.limit == 8
        # Two B requests are queued (no B connection exists yet).
        b_origin = request_origin(httpx.Request("GET", "http://b.example.com/"))
        transport._enter(b_origin)
        transport._enter(b_origin)
        transport._register_bound(b_origin)
        assert admission.limit == 1
        await transport.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        assert admission.limit == 1, "origin A dropped queued origin B's bound"
        # Once B's requests have left, B no longer constrains A.
        transport._leave(b_origin)
        transport._leave(b_origin)
        await transport.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        assert admission.limit == 8
        assert transport._active == {}

    asyncio.run(run())


class _FakeDrainingHTTP2Connection(_FakeHTTP2Connection):
    """An HTTP/2 connection that received GOAWAY: open, but takes no new streams."""

    def is_available(self) -> bool:
        return False


def test_draining_http2_connection_does_not_count_as_capacity() -> None:
    from camunda_orchestration_sdk.runtime.pool_admission import negotiated_bound

    inner = _FakeTransport(b"HTTP/2")
    inner._pool._connections = [_FakePooled(_FakeDrainingHTTP2Connection(8))]
    assert negotiated_bound(inner, POOL_CAPACITY) == 1
    inner._pool._connections.append(_FakePooled(_FakeHTTP2Connection(4)))
    assert negotiated_bound(inner, POOL_CAPACITY) == 4


class _FailingTransport(_FakeTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)


@pytest.mark.parametrize("overflow", ["WAIT", "FAIL_FAST"])
def test_failed_first_request_does_not_leave_a_bound(overflow: str) -> None:
    """A first request that fails (or is rejected) before any connection exists
    must not leave its serialising bound constraining other mounts."""
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AdmittedTransport,
        AsyncPoolAdmission,
        PoolOverflowError,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        admission.overflow = "FAIL_FAST" if overflow == "FAIL_FAST" else "WAIT"
        good, good_inner = _wrapped(b"HTTP/2", admission)
        good_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(8))]
        await good.handle_async_request(httpx.Request("GET", "http://example.com/"))
        assert admission.limit == 8
        failing_inner = _FailingTransport(b"HTTP/2")
        failing = AdmittedTransport(failing_inner, admission, stream_aware=True)
        if overflow == "FAIL_FAST":
            await admission.acquire()  # saturate the serialised bound
            with pytest.raises(PoolOverflowError):
                await failing.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
            admission.release()
        else:
            with pytest.raises(httpx.ConnectError):
                await failing.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert admission.limit == 8, "a connectionless bound outlived its request"

    asyncio.run(run())


def test_pruning_stale_bounds_does_not_wake_past_the_current_origin() -> None:
    """With stale A=1 and B=8, re-reading B (whose connection is gone) must
    shrink B before A is pruned, so queued B callers are not granted at 8."""
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        request_origin,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        transport, _inner = _wrapped(b"HTTP/2", admission)
        a = request_origin(httpx.Request("GET", "http://a.example.com/"))
        b = request_origin(httpx.Request("GET", "http://b.example.com/"))
        admission.set_bound(transport, 8, b)
        admission.set_bound(transport, 1, a)
        await admission.acquire()
        waiters = [asyncio.ensure_future(admission.acquire()) for _ in range(7)]
        await asyncio.sleep(0.01)
        assert admission.waiting == 7
        transport._enter(b)
        transport._register_bound(b)
        await asyncio.sleep(0.01)
        assert sum(w.done() for w in waiters) == 0, "pruning woke queued callers"
        for w in waiters:
            w.cancel()
        await asyncio.gather(*waiters, return_exceptions=True)

    asyncio.run(run())


def test_queued_request_revalidates_bound_after_reconnect() -> None:
    """A caller queued under an 8-stream connection must not dispatch onto an
    unnegotiated replacement alongside the others once that connection is gone."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True, wait_timeout_s=10.0)
        transport, inner = _wrapped(b"HTTP/2", admission)
        inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(8))]
        await transport.handle_async_request(httpx.Request("GET", "http://example.com/"))
        assert admission.limit == 8
        for _ in range(8):
            await admission.acquire()
        queued = asyncio.ensure_future(
            transport.handle_async_request(httpx.Request("GET", "http://example.com/"))
        )
        await asyncio.sleep(0.01)
        dispatched = len(inner.limits_at_dispatch)
        inner._pool._connections = [_FakePooled(None)]  # replacement, not negotiated
        inner.version = b"unknown"
        admission.release()  # grants the queued caller a permit under the old bound
        await asyncio.sleep(0.01)
        assert len(inner.limits_at_dispatch) == dispatched, "dispatched past the new bound"
        for _ in range(7):
            admission.release()
        await asyncio.wait_for(queued, 5)
        assert inner.limits_at_dispatch[-1] == 1
        assert admission.in_flight == 0

    asyncio.run(run())


def test_cancelled_waiters_do_not_accumulate() -> None:
    """Cancelled waiters are pruned on cancellation, not left in the queue until
    they reach its head: many cancellations behind a held permit stay bounded."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(1, wait_timeout_s=10.0)
        await admission.acquire()
        for _ in range(50):
            waiters = [asyncio.ensure_future(admission.acquire()) for _ in range(20)]
            await asyncio.sleep(0)
            for w in waiters:
                w.cancel()
            await asyncio.gather(*waiters, return_exceptions=True)
            assert admission.waiting == 0
            assert len(admission._semaphore._waiters) == 0
        assert admission.in_flight == 1
        admission.release()
        await admission.acquire()

    asyncio.run(run())


def test_reconnect_revalidation_preserves_fifo_order() -> None:
    """Three queued callers granted under a 3-stream bound must dispatch in
    arrival order when a reconnect shrinks the bound to 1 before they resume."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True, wait_timeout_s=10.0)
        transport, inner = _wrapped(b"HTTP/2", admission)
        inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(3))]
        await transport.handle_async_request(httpx.Request("GET", "http://example.com/"))
        assert admission.limit == 3
        for _ in range(3):
            await admission.acquire()
        order: list[str] = []

        async def call(name: str) -> None:
            await transport.handle_async_request(httpx.Request("GET", "http://example.com/"))
            order.append(name)

        queued = []
        for name in "abc":
            queued.append(asyncio.ensure_future(call(name)))
            await asyncio.sleep(0.01)  # deterministic arrival order
        inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(1))]
        inner.version = b"HTTP/2"
        for _ in range(3):
            admission.release()  # grants all three under the old bound of 3
        await asyncio.wait_for(asyncio.gather(*queued), 5)
        assert order == ["a", "b", "c"], "a newer caller overtook an older one"
        assert admission.in_flight == 0

    asyncio.run(run())


def test_idle_bound_of_another_mount_is_pruned() -> None:
    """A mount whose last connection closed with no request left must not pin the
    shared limit when traffic flows through another mount."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        a, a_inner = _wrapped(b"HTTP/2", admission)
        b, b_inner = _wrapped(b"HTTP/2", admission)
        a_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(2))]
        b_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(8))]
        await a.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        await b.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert admission.limit == 2
        a_inner._pool._connections = []  # A's last connection is gone
        await b.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert admission.limit == 8, "an idle mount's stale bound pinned the limit"

    asyncio.run(run())


def test_expired_connection_of_another_mount_is_pruned() -> None:
    """A mount whose only retained connection has expired must not pin the shared
    limit: httpcore only drops expired entries during its own pool cleanup."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        a, a_inner = _wrapped(b"HTTP/2", admission)
        b, b_inner = _wrapped(b"HTTP/2", admission)
        a_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(2))]
        b_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(8))]
        await a.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        await b.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert admission.limit == 2
        a_inner._pool._connections[0].expired = True  # retained but expired
        await b.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert admission.limit == 8, "an expired connection's bound pinned the limit"

    asyncio.run(run())


def _revoked_setup() -> Any:
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    admission = AsyncPoolAdmission(4, stream_aware=True, wait_timeout_s=10.0)
    admission.set_limit(4)
    return admission


def test_revoked_tickets_keep_queue_position_against_later_waiter() -> None:
    """Grants revoked by a shrink keep their FIFO places: a waiter queued after
    them must not be dispatched first when the surviving holder releases."""

    async def run() -> None:
        admission = _revoked_setup()
        for _ in range(4):
            await admission.acquire()
        order: list[str] = []
        shrink = {"done": False}

        def revalidate() -> None:
            if not shrink["done"]:
                shrink["done"] = True
                admission.set_limit(1)

        async def call(name: str) -> None:
            await admission.admit(revalidate=revalidate)
            order.append(name)
            await asyncio.sleep(0)
            admission.release()

        tasks = []
        for name in "abcd":
            tasks.append(asyncio.ensure_future(call(name)))
            await asyncio.sleep(0.01)
        for _ in range(3):
            admission.release()  # grants a, b, c; d still queued
        for _ in range(4):
            await asyncio.sleep(0)
        admission.release()  # last original holder
        await asyncio.wait_for(asyncio.gather(*tasks), 5)
        assert order == ["a", "b", "c", "d"], order
        assert admission.in_flight == 0

    asyncio.run(run())


def test_revoked_tickets_keep_queue_position_against_fresh_arrival() -> None:
    """A fresh acquisition after a shrink must queue behind revoked grants."""

    async def run() -> None:
        admission = _revoked_setup()
        for _ in range(4):
            await admission.acquire()
        order: list[str] = []
        shrink = {"done": False}

        def revalidate() -> None:
            if not shrink["done"]:
                shrink["done"] = True
                admission.set_limit(1)

        async def call(name: str) -> None:
            await admission.admit(revalidate=revalidate)
            order.append(name)
            await asyncio.sleep(0)
            admission.release()

        tasks = []
        for name in "abc":
            tasks.append(asyncio.ensure_future(call(name)))
            await asyncio.sleep(0.01)
        for _ in range(4):
            admission.release()  # grants a, b, c; one permit free under 4
        await asyncio.sleep(0)  # a confirms and revokes b, c
        tasks.append(asyncio.ensure_future(call("e")))
        await asyncio.wait_for(asyncio.gather(*tasks), 5)
        assert order == ["a", "b", "c", "e"], order
        assert admission.in_flight == 0

    asyncio.run(run())


@pytest.mark.parametrize("negotiated", ["http1", "http2"])
def test_unnegotiated_connection_keeps_admission_conservative(negotiated: str) -> None:
    """A same-origin connection still negotiating may settle on a lower stream
    limit than a live sibling, so its presence keeps the bound at 1."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        version = b"HTTP/2" if negotiated == "http2" else b"HTTP/1.1"
        transport, inner = _wrapped(version, admission)
        live = (
            _FakeHTTP2Connection(POOL_CAPACITY)
            if negotiated == "http2"
            else _FakeHTTP11Connection()
        )
        inner._pool._connections = [_FakePooled(live), _FakePooled(None)]
        await transport.handle_async_request(httpx.Request("GET", "http://example.com/"))
        assert inner.limits_at_dispatch[-1] == 1, "admitted past a negotiating connection"

    asyncio.run(run())


def test_http1_only_mount_prunes_stale_bounds_and_keeps_one_key() -> None:
    """An HTTP/1-only mount prunes an idle HTTP/2 mount's stale bound, and keeps
    one constant bound rather than one per origin it ever saw."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(POOL_CAPACITY, stream_aware=True)
        a, a_inner = _wrapped(b"HTTP/2", admission)
        b, _b_inner = _wrapped(b"HTTP/1.1", admission, stream_aware=False)
        a_inner._pool._connections = [_FakePooled(_FakeHTTP2Connection(2))]
        await a.handle_async_request(httpx.Request("GET", "http://a.example.com/"))
        for i in range(5):
            await b.handle_async_request(httpx.Request("GET", f"http://b{i}.example.com/"))
        assert admission.limit == 2
        assert len(admission._bounds[b]) == 1, "HTTP/1-only bounds grew per origin"
        a_inner._pool._connections = []  # A's last connection is gone
        await b.handle_async_request(httpx.Request("GET", "http://b.example.com/"))
        assert admission.limit == POOL_CAPACITY, "a stale HTTP/2 bound capped HTTP/1"

    asyncio.run(run())


# Limits are per mount: a stream limit negotiated on one mount's pool says nothing
# about another mount's pool
# (https://github.com/camunda/orchestration-cluster-api-python/issues/698).


class _HeldHTTP11Server:
    """HTTP/1.1 server on the test's own loop that answers once ``released`` is set."""

    def __init__(self) -> None:
        self.released = asyncio.Event()
        self.in_flight = 0
        self.port = 0
        self._server: asyncio.base_events.Server | None = None

    async def __aenter__(self) -> _HeldHTTP11Server:
        self._server = await asyncio.start_server(self._handle, "127.0.0.1", 0)
        self.port = self._server.sockets[0].getsockname()[1]
        return self

    async def __aexit__(self, *_: Any) -> None:
        self.released.set()
        assert self._server is not None
        self._server.close()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await reader.readuntil(b"\r\n\r\n")
            self.in_flight += 1
            await self.released.wait()
            self.in_flight -= 1
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\n{}"
            )
            await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.close()


async def _until(condition: Any) -> None:
    """Wait for ``condition``; the bound is a safety net, not a timing assertion."""
    for _ in range(1000):
        if condition():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condition not reached")


@pytest.mark.parametrize("overflow", ["WAIT", "FAIL_FAST"])
@pytest.mark.parametrize("h2_active", [False, True], ids=["h2-idle", "h2-active"])
def test_http2_mount_does_not_limit_http1_mount(overflow: str, h2_active: bool) -> None:
    """With one h2c mount and one HTTP/1.1 mount, HTTP/1.1 requests use the free
    pool capacity whether the HTTP/2 connection is idle or saturated, while the
    HTTP/2 mount stays held to its own stream limit."""
    from camunda_orchestration_sdk.runtime.pool_admission import (
        PoolOverflowError,
        install_pool_admission,
    )

    async def run(h2_server: _H2Server) -> None:
        limits = httpx.Limits(max_connections=POOL_CAPACITY)
        async with _HeldHTTP11Server() as h1_server:
            h1_url = f"http://127.0.0.1:{h1_server.port}/"
            h2_url = f"http://127.0.0.1:{h2_server.port}/"
            httpx_args: dict[str, Any] = {
                "timeout": 60.0,
                "mounts": {
                    f"http://127.0.0.1:{h2_server.port}": httpx.AsyncHTTPTransport(
                        http1=False, http2=True, limits=limits
                    ),
                    f"http://127.0.0.1:{h1_server.port}": httpx.AsyncHTTPTransport(
                        limits=limits
                    ),
                },
            }
            client = httpx.AsyncClient(**httpx_args)
            admission = install_pool_admission(
                client, httpx_args, overflow="FAIL_FAST" if overflow == "FAIL_FAST" else "WAIT"
            )
            assert admission is not None
            async with client:
                h2_server.release()
                (await client.get(h2_url)).raise_for_status()
                h2_server.hold_next()

                tasks: list[asyncio.Future[httpx.Response]] = []
                if h2_active:
                    tasks += [asyncio.ensure_future(client.get(h2_url)) for _ in range(MAX_STREAMS)]
                    await _until(lambda: h2_server.in_flight == MAX_STREAMS)
                h1_calls = POOL_CAPACITY - len(tasks)
                tasks += [asyncio.ensure_future(client.get(h1_url)) for _ in range(h1_calls)]
                await _until(
                    lambda: h1_server.in_flight == h1_calls or any(t.done() for t in tasks)
                )
                assert h1_server.in_flight == h1_calls
                assert admission.in_flight == POOL_CAPACITY and admission.waiting == 0

                # The mounts still share the client-wide capacity.
                if overflow == "FAIL_FAST":
                    with pytest.raises(PoolOverflowError, match=f"{POOL_CAPACITY} in flight"):
                        await client.get(h1_url)
                else:
                    tasks.append(asyncio.ensure_future(client.get(h1_url)))
                    await _until(lambda: admission.waiting == 1)

                h1_server.released.set()
                h2_server.release()
                for response in await asyncio.gather(*tasks):
                    response.raise_for_status()
                assert admission.in_flight == 0 and admission.waiting == 0
                assert not admission._semaphore._lanes

    with _H2Server(hold=True) as h2_server:
        asyncio.run(run(h2_server))
        assert h2_server.max_in_flight <= MAX_STREAMS


@pytest.mark.parametrize("overflow", ["WAIT", "FAIL_FAST"])
def test_http1_load_does_not_use_up_http2_streams(overflow: str) -> None:
    """HTTP/1.1 requests in flight take no HTTP/2 stream, so they must not push an
    HTTP/2 mount past its limit; the mount's own requests still do."""
    from camunda_orchestration_sdk.runtime.pool_admission import (
        AsyncPoolAdmission,
        PoolOverflowError,
    )

    async def run() -> None:
        admission = AsyncPoolAdmission(
            POOL_CAPACITY,
            stream_aware=True,
            overflow="FAIL_FAST" if overflow == "FAIL_FAST" else "WAIT",
        )
        h2, h1 = _FakeTransport(b"HTTP/2"), _FakeTransport(b"HTTP/1.1")
        admission.set_bound(h2, 2)
        admission.set_bound(h1, POOL_CAPACITY)
        for _ in range(5):
            await admission.admit(owner=h1)
        for _ in range(2):
            await asyncio.wait_for(admission.admit(owner=h2), 5)
        if overflow == "FAIL_FAST":
            with pytest.raises(PoolOverflowError, match="2 in flight"):
                await admission.admit(owner=h2)
            return
        queued_h2 = asyncio.ensure_future(admission.admit(owner=h2))
        await _until(lambda: admission.waiting == 1)
        # A queued HTTP/2 caller does not block a newer HTTP/1.1 one.
        await asyncio.wait_for(admission.admit(owner=h1), 5)
        assert admission.in_flight == POOL_CAPACITY and not queued_h2.done()
        # At capacity, a freed permit goes to the oldest caller whose mount has room.
        queued_h1 = asyncio.ensure_future(admission.admit(owner=h1))
        await _until(lambda: admission.waiting == 2)
        admission.release(h1)
        await asyncio.wait_for(queued_h1, 5)
        assert not queued_h2.done(), "admitted past the HTTP/2 stream limit"
        queued_h1 = asyncio.ensure_future(admission.admit(owner=h1))
        await _until(lambda: admission.waiting == 2)
        admission.release(h2)
        await asyncio.wait_for(queued_h2, 5)
        assert not queued_h1.done(), "a newer caller overtook an older one"
        admission.release(h2)
        await asyncio.wait_for(queued_h1, 5)

    asyncio.run(run())


def test_permit_revoked_on_one_mount_wakes_another() -> None:
    """When a shrink revokes a grant on one mount, the freed capacity goes to a
    caller queued on another mount instead of being lost."""
    from camunda_orchestration_sdk.runtime.pool_admission import AsyncPoolAdmission

    async def run() -> None:
        admission = AsyncPoolAdmission(2, stream_aware=True)
        h2, h1 = _FakeTransport(b"HTTP/2"), _FakeTransport(b"HTTP/1.1")
        admission.set_bound(h2, 2)
        admission.set_bound(h1, 2)
        await admission.admit(owner=h2)
        await admission.admit(owner=h1)
        shrunk = asyncio.ensure_future(
            admission.admit(revalidate=lambda: admission.set_bound(h2, 1), owner=h2)
        )
        await _until(lambda: admission.waiting == 1)
        waiting = asyncio.ensure_future(admission.admit(owner=h1))
        await _until(lambda: admission.waiting == 2)
        admission.release(h1)  # granted to h2's caller, which then finds h2 full
        await asyncio.wait_for(waiting, 5)
        assert not shrunk.done()
        admission.release(h2)
        await asyncio.wait_for(shrunk, 5)
        admission.release(h2)
        admission.release(h1)
        assert admission.in_flight == 0
        assert not admission._semaphore._lanes

    asyncio.run(run())


def test_transport_mounted_twice_shares_one_limit() -> None:
    """Patterns that map to one transport share its pool, so they must share its
    stream limit too, not get one each."""
    from camunda_orchestration_sdk.runtime.pool_admission import install_pool_admission

    transport = httpx.AsyncHTTPTransport(http2=True)
    httpx_args: dict[str, Any] = {
        "transport": transport,
        "mounts": {"http://a.example.com": transport, "http://b.example.com": transport},
    }
    client = httpx.AsyncClient(**httpx_args)
    install_pool_admission(client, httpx_args)
    assert {id(t) for t in client._mounts.values()} == {id(client._transport)}
