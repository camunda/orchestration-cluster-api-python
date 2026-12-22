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

    def __init__(self, max_streams: int = MAX_STREAMS) -> None:
        self.max_streams = max_streams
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


def test_stream_wait_is_queued_not_server_time(server: _H2Server) -> None:
    """Under WAIT, the wait for a free stream happens in the SDK queue: it is
    reported as ``queued_ms`` and ``server_ms`` stays near the server latency."""

    from camunda_orchestration_sdk.runtime.pool_admission import TIMING_EXTENSION

    async def run() -> list[httpx.Response]:
        client, admission = _admitted_client(wait_timeout_ms=60_000)
        async with client:
            url = f"http://127.0.0.1:{server.port}/"
            (await client.get(url)).raise_for_status()
            responses = await asyncio.gather(*(client.get(url) for _ in range(6)))
            assert admission.in_flight == 0
            return responses

    responses = asyncio.run(run())
    assert server.max_in_flight <= MAX_STREAMS
    timings = [r.extensions[TIMING_EXTENSION] for r in responses]
    # 6 calls over 2 streams take 3 rounds: some must have queued for >= 1 round.
    assert max(t.queued_ms for t in timings) >= LATENCY_S * 1000 * 0.9
    # Without stream-aware admission the queued calls would spend 2-3 rounds in
    # server_ms. Generous bound: a safety net, not a timing assertion.
    assert max(t.server_ms for t in timings) < LATENCY_S * 1000 * 1.9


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
