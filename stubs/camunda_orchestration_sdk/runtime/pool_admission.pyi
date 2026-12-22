from __future__ import annotations

import asyncio
import contextlib
import contextvars
from collections.abc import AsyncIterator, Iterator, Mapping
from dataclasses import dataclass
from types import TracebackType
from typing import Literal
import httpx
from .clock import Clock

PoolOverflowPolicy = Literal["WAIT", "FAIL_FAST"]
DEFAULT_MAX_CONNECTIONS = 100
DEFAULT_POOL_WAIT_TIMEOUT_S = 5.0
TIMING_EXTENSION = "camunda_timing"
_INJECTED_CLOCK_POLL_S = 0.005

class PoolOverflowError(httpx.PoolTimeout): ...
class AdmissionDeadlineExceeded(PoolOverflowError): ...

@dataclass(frozen=True)
class _CallerDeadline:
    at: float
    clock: Clock
    def remaining(self) -> float: ...

_admission_deadline: contextvars.ContextVar[tuple[_CallerDeadline, ...]] = (
    contextvars.ContextVar("camunda_admission_deadline", default=())
)

@contextlib.contextmanager
def admission_deadline(
    remaining_s: float, *, clock: Clock | None = None
) -> Iterator[None]: ...
def is_pool_overflow(exc: BaseException) -> bool: ...
@dataclass(frozen=True)
class CallTiming:
    queued_ms: float
    server_ms: float

def pool_capacity(httpx_args: Mapping[str, object] | None) -> int | None: ...

_UNKNOWN = object()

def transport_capacity(transport: httpx.AsyncBaseTransport) -> int | None | object: ...
def http2_enabled(transport: httpx.AsyncBaseTransport) -> bool | None: ...
def http2_stream_limit(transport: httpx.AsyncBaseTransport) -> int | None: ...

class AsyncPoolAdmission:
    def __init__(
        self,
        capacity: int,
        *,
        overflow: PoolOverflowPolicy = "WAIT",
        wait_timeout_s: float | None = None,
        stream_aware: bool = False,
    ) -> None: ...
    @property
    def limit(self) -> int: ...
    def set_limit(self, limit: int) -> None: ...
    def _return_permit(self) -> None: ...
    @property
    def in_flight(self) -> int: ...
    @property
    def waiting(self) -> int: ...
    async def acquire(self, request: httpx.Request | None = None) -> None: ...
    def _effective_wait_timeout(
        self, request: httpx.Request | None
    ) -> float | None: ...
    async def _wait_for_permit(
        self, deadlines: tuple[_CallerDeadline, ...], policy_at: float | None = None
    ) -> Literal["acquired", "caller", "policy"]: ...
    async def _abandon(self, acquire: "asyncio.Future[Literal[True]]") -> bool: ...
    def _release_if_acquired(
        self, acquire: "asyncio.Future[Literal[True]]"
    ) -> None: ...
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
    def _follow_negotiated_capacity(self, response: httpx.Response) -> None: ...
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
