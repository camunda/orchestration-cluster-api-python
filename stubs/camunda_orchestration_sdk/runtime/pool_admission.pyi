from __future__ import annotations

from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from types import TracebackType
from typing import Literal
import httpx

PoolOverflowPolicy = Literal["WAIT", "FAIL_FAST"]
DEFAULT_MAX_CONNECTIONS = 100
DEFAULT_POOL_WAIT_TIMEOUT_S = 5.0
TIMING_EXTENSION = "camunda_timing"

class PoolOverflowError(httpx.PoolTimeout): ...

def is_pool_overflow(exc: BaseException) -> bool: ...
@dataclass(frozen=True)
class CallTiming:
    queued_ms: float
    server_ms: float

def pool_capacity(httpx_args: Mapping[str, object] | None) -> int | None: ...

_UNKNOWN = object()

def transport_capacity(transport: httpx.AsyncBaseTransport) -> int | None | object: ...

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
    async def __aenter__(self) -> "AdmittedTransport": ...
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None = None,
        exc_value: BaseException | None = None,
        traceback: TracebackType | None = None,
    ) -> None: ...
    async def aclose(self) -> None: ...

def install_pool_admission(
    async_client: httpx.AsyncClient,
    httpx_args: Mapping[str, object] | None,
    *,
    overflow: PoolOverflowPolicy | None = None,
    wait_timeout_ms: int | None = None,
    timeout_configured: bool = True,
) -> AsyncPoolAdmission | None: ...
