from __future__ import annotations

from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from typing import Any, Literal
import httpx

PoolOverflowPolicy = Literal["WAIT", "FAIL_FAST"]
DEFAULT_MAX_CONNECTIONS = 100
HTTP2_STREAMS_PER_CONNECTION = 100
TIMING_EXTENSION = "camunda_timing"

class PoolOverflowError(httpx.PoolTimeout): ...

@dataclass(frozen=True)
class CallTiming:
    queued_ms: float
    server_ms: float

def pool_capacity(httpx_args: Mapping[str, Any] | None) -> int | None: ...

class AsyncPoolAdmission:
    def __init__(
        self,
        capacity: int,
        *,
        overflow: PoolOverflowPolicy = "WAIT",
        wait_timeout_s: float | None = None,
    ) -> None: ...
    @property
    def in_flight(self) -> int: ...
    @property
    def waiting(self) -> int: ...
    async def acquire(self, request: httpx.Request | None = None) -> None: ...
    def release(self) -> None: ...

class _ReleasingStream(httpx.AsyncByteStream):
    def __init__(
        self, inner: httpx.AsyncByteStream, admission: AsyncPoolAdmission
    ) -> None: ...
    def __aiter__(self) -> AsyncIterator[bytes]: ...
    async def aclose(self) -> None: ...

class AdmittedTransport(httpx.AsyncBaseTransport):
    def __init__(
        self, inner: httpx.AsyncBaseTransport, admission: AsyncPoolAdmission
    ) -> None: ...
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response: ...
    async def aclose(self) -> None: ...

def install_pool_admission(
    async_client: httpx.AsyncClient,
    httpx_args: Mapping[str, Any] | None,
    *,
    overflow: PoolOverflowPolicy | None = None,
    wait_timeout_ms: int | None = None,
) -> AsyncPoolAdmission | None: ...
