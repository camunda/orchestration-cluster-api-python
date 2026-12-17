"""Regression guard: the async client must not collapse under concurrency.

httpcore's connection pool queues every request that cannot get a connection and
rescans the whole queue on each state change, so with many more concurrent calls
than pooled connections its cost grows quadratically and throughput collapses
(https://github.com/camunda/orchestration-cluster-api-python/issues/642).

The SDK bounds in-flight calls to the pool's wire capacity before they reach
httpx. These tests cover the defect class on a real local HTTP/1.1 server:
throughput must plateau, not fall, as concurrency rises past the pool size,
admitted in-flight requests must never exceed the pool size, and the overflow
policy and timing split must behave as configured.
"""

from __future__ import annotations

import asyncio
import json
import threading
import time
from collections.abc import Iterator
from typing import Any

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

    def __enter__(self) -> _Server:
        self._thread.start()
        self._ready.wait(10)
        return self

    def __exit__(self, *_: Any) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(10)

    def _run(self) -> None:
        asyncio.set_event_loop(self._loop)
        server = self._loop.run_until_complete(
            asyncio.start_server(self._handle, "127.0.0.1", 0, backlog=4096)
        )
        self.port = server.sockets[0].getsockname()[1]
        self._ready.set()
        self._loop.run_forever()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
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


def _client(port: int, **config: str) -> Any:
    from camunda_orchestration_sdk import CamundaAsyncClient

    return CamundaAsyncClient(
        configuration={
            "CAMUNDA_REST_ADDRESS": f"http://127.0.0.1:{port}/v2",
            "CAMUNDA_AUTH_STRATEGY": "NONE",
            "CAMUNDA_SDK_BACKPRESSURE_PROFILE": "LEGACY",
            **config,
        }
    )


def _creation() -> Any:
    from camunda_orchestration_sdk import ProcessCreationById, ProcessDefinitionId

    return ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))


async def _rate(client: Any, n: int) -> float:
    start = time.perf_counter()
    await asyncio.gather(*(client.create_process_instance(data=_creation()) for _ in range(n)))
    return n / (time.perf_counter() - start)


def test_throughput_plateaus_instead_of_collapsing(server: _Server) -> None:
    async def run() -> tuple[float, float]:
        async with _client(server.port) as client:
            await _rate(client, 100)  # warm the pool's connections
            # Best of three damps scheduler noise; the bound is about shape, not speed.
            at_200 = max([await _rate(client, 200) for _ in range(3)])
            at_1000 = max([await _rate(client, 1000) for _ in range(3)])
            return at_200, at_1000

    at_200, at_1000 = asyncio.run(run())
    assert at_1000 >= 0.9 * at_200, (
        f"throughput collapsed: {at_1000:.0f}/s at 1,000 concurrent vs {at_200:.0f}/s at 200"
    )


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
