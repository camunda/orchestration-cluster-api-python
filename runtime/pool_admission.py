"""Bound the async client's in-flight requests to the httpx pool's wire capacity.

httpcore's ``AsyncConnectionPool`` keeps every request that cannot get a
connection in an internal queue, and on every state change rescans all queued
requests against all connections (``_assign_requests_to_connections``). That work
is quadratic in the number of waiting callers, so with many concurrent calls the
client spends its time in the pool instead of on the wire and throughput
collapses.

This module keeps that queue empty. An :class:`AdmittedTransport` wraps the
httpx transport and admits at most *capacity* requests (the pool's wire
capacity) at once through an :class:`AsyncPoolAdmission` owned by the client and
shared by every call. A request holds its admission until its response is
closed, so httpcore always has a free connection for every request it sees.

Overflow (all capacity in use) follows the configured policy:

- ``WAIT`` (default): wait for admission in the SDK's own O(1) FIFO up to a
  deadline (``CAMUNDA_HTTP_POOL_WAIT_TIMEOUT_MS``, else the client's httpx pool
  timeout when one was configured, else :data:`DEFAULT_POOL_WAIT_TIMEOUT_S`),
  then raise :class:`PoolOverflowError`.
- ``FAIL_FAST``: raise :class:`PoolOverflowError` at once.

:class:`PoolOverflowError` subclasses ``httpx.PoolTimeout``, the error httpx
already raised when its own pool wait timed out. It is a local rejection, so
the SDK's automatic retries never retry it (see :func:`is_pool_overflow`).

Capacity is the smallest ``max_connections`` of the pools the client actually
uses (its default transport and every mount, including a caller-supplied
``transport``). HTTP/2 is only negotiated, never guaranteed, so capacity is
never multiplied by the stream count: a server that answers with HTTP/1.1 still
gets one request per connection.

Admission bounds HTTP/1.1 connection capacity only. Over HTTP/2, an admitted
request can still wait inside httpcore for a free stream when the server allows
fewer concurrent streams than the capacity. That wait is outside ``FAIL_FAST``
and the ``WAIT`` deadline, and it is counted in ``server_ms``.

Each admitted response carries a :class:`CallTiming` in
``response.extensions["camunda_timing"]``: ``queued_ms`` (waiting for admission)
separate from ``server_ms`` (request sent until response headers received).
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import time
from collections.abc import AsyncIterator, Iterator, Mapping
from dataclasses import dataclass
from types import TracebackType
from typing import Literal

import httpx

from .clock import live_clock

PoolOverflowPolicy = Literal["WAIT", "FAIL_FAST"]

#: httpx's default ``max_connections``.
DEFAULT_MAX_CONNECTIONS = 100
#: Admission deadline when no wait timeout and no httpx timeout were configured
#: (httpx's own default pool timeout).
DEFAULT_POOL_WAIT_TIMEOUT_S = 5.0

TIMING_EXTENSION = "camunda_timing"


class PoolOverflowError(httpx.PoolTimeout):
    """No pool capacity was free within the overflow policy's limit."""


class AdmissionDeadlineExceeded(PoolOverflowError):
    """The caller's own deadline (e.g. ``ConsistencyOptions.wait_up_to_ms``) ran out
    before the request was admitted, so it was never sent."""


#: Absolute ``live_clock.now()`` instant by which the current call must be admitted,
#: set by callers with their own budget (the eventual-consistency poller).
_admission_deadline: contextvars.ContextVar[float | None] = contextvars.ContextVar(
    "camunda_admission_deadline", default=None
)


@contextlib.contextmanager
def admission_deadline(remaining_s: float) -> Iterator[None]:
    """Bound admission waits inside this block to ``remaining_s`` seconds from now.

    Nested deadlines keep the earliest one. A request that cannot be admitted in
    time raises :class:`AdmissionDeadlineExceeded` and is never sent.
    """

    deadline = live_clock.now() + max(0.0, remaining_s)
    outer = _admission_deadline.get()
    if outer is not None:
        deadline = min(deadline, outer)
    token = _admission_deadline.set(deadline)
    try:
        yield
    finally:
        _admission_deadline.reset(token)


def is_pool_overflow(exc: BaseException) -> bool:
    """Whether ``exc`` is the SDK's own admission rejection (never retried)."""
    return isinstance(exc, PoolOverflowError)


@dataclass(frozen=True)
class CallTiming:
    """Per-request timing split: admission wait versus time on the wire."""

    queued_ms: float
    """Time from the call reaching the transport until it was admitted to the pool."""
    server_ms: float
    """Time from sending the request until the response headers arrived."""


def pool_capacity(httpx_args: Mapping[str, object] | None) -> int | None:
    """Return the wire capacity of the pool that ``httpx_args`` configures.

    Capacity is ``max_connections`` (httpx default 100). ``http2`` does not
    raise it: HTTP/2 is negotiated, and an HTTP/1.1 server carries one request
    per connection. ``None`` means the pool is unbounded.
    """

    args = httpx_args or {}
    limits = args.get("limits")
    if isinstance(limits, httpx.Limits):
        return limits.max_connections
    return DEFAULT_MAX_CONNECTIONS


_UNKNOWN = object()


def transport_capacity(transport: httpx.AsyncBaseTransport) -> int | None | object:
    """``max_connections`` of a transport's httpcore pool, ``None`` if unbounded,
    or ``_UNKNOWN`` when the transport does not expose one."""

    pool = getattr(transport, "_pool", None)
    if pool is None or not hasattr(pool, "_max_connections"):
        return _UNKNOWN
    value = pool._max_connections
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return _UNKNOWN


class AsyncPoolAdmission:
    """Client-wide admission permits sized to the pool's wire capacity."""

    def __init__(
        self,
        capacity: int,
        *,
        overflow: PoolOverflowPolicy = "WAIT",
        wait_timeout_s: float | None = None,
    ) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.overflow: PoolOverflowPolicy = overflow
        self.wait_timeout_s = wait_timeout_s
        self._semaphore = asyncio.Semaphore(capacity)
        self._in_flight = 0
        self._waiting = 0

    @property
    def in_flight(self) -> int:
        """Requests currently admitted (holding a pool slot)."""
        return self._in_flight

    @property
    def waiting(self) -> int:
        """Requests currently waiting for admission."""
        return self._waiting

    async def acquire(self, request: httpx.Request | None = None) -> None:
        """Take one permit, applying the overflow policy when none is free."""

        deadline = _admission_deadline.get()
        caller_budget_s: float | None = None
        if deadline is not None:
            caller_budget_s = deadline - live_clock.now()
            if caller_budget_s <= 0:
                raise AdmissionDeadlineExceeded(
                    "Caller deadline expired before the request was admitted",
                    request=request,
                )
        if not self._semaphore.locked():
            await self._semaphore.acquire()
            self._in_flight += 1
            return
        if self.overflow == "FAIL_FAST":
            raise PoolOverflowError(
                f"HTTP pool is at capacity ({self.capacity} in flight); "
                "CAMUNDA_HTTP_POOL_OVERFLOW=FAIL_FAST",
                request=request,
            )
        timeout_s = self.wait_timeout_s
        caller_bound = caller_budget_s is not None and (
            timeout_s is None or caller_budget_s < timeout_s
        )
        if caller_bound:
            timeout_s = caller_budget_s
        self._waiting += 1
        try:
            if timeout_s is None:
                await self._semaphore.acquire()
            else:
                await asyncio.wait_for(self._semaphore.acquire(), timeout_s)
        except asyncio.TimeoutError:
            if caller_bound:
                raise AdmissionDeadlineExceeded(
                    f"Caller deadline expired after {timeout_s:.3f}s waiting for HTTP "
                    f"pool capacity ({self.capacity} in flight)",
                    request=request,
                ) from None
            raise PoolOverflowError(
                f"Timed out after {self.wait_timeout_s}s waiting for HTTP pool capacity "
                f"({self.capacity} in flight)",
                request=request,
            ) from None
        finally:
            self._waiting -= 1
        if deadline is not None and live_clock.now() >= deadline:
            # A permit released before expiry can still resume us after it: the
            # caller's budget is spent, so hand the permit back instead of sending.
            self._semaphore.release()
            raise AdmissionDeadlineExceeded(
                "Caller deadline expired before the queued request was resumed",
                request=request,
            )
        self._in_flight += 1

    def release(self) -> None:
        """Return one permit."""

        self._in_flight -= 1
        self._semaphore.release()


class _ReleasingStream(httpx.AsyncByteStream):
    """Response stream that returns its admission permit once, when closed."""

    def __init__(
        self, inner: httpx.AsyncByteStream, admission: AsyncPoolAdmission
    ) -> None:
        self._inner = inner
        self._admission: AsyncPoolAdmission | None = admission

    def __aiter__(self) -> AsyncIterator[bytes]:
        return self._inner.__aiter__()

    async def aclose(self) -> None:
        try:
            await self._inner.aclose()
        finally:
            admission, self._admission = self._admission, None
            if admission is not None:
                admission.release()


class AdmittedTransport(httpx.AsyncBaseTransport):
    """Transport wrapper that admits requests through an :class:`AsyncPoolAdmission`."""

    def __init__(
        self, inner: httpx.AsyncBaseTransport, admission: AsyncPoolAdmission
    ) -> None:
        self.inner = inner
        self.admission = admission

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        start = time.perf_counter()
        await self.admission.acquire(request)
        sent = time.perf_counter()
        try:
            response = await self.inner.handle_async_request(request)
        except BaseException:
            self.admission.release()
            raise
        done = time.perf_counter()
        response.extensions = {
            **response.extensions,
            TIMING_EXTENSION: CallTiming(
                queued_ms=(sent - start) * 1000.0,
                server_ms=(done - sent) * 1000.0,
            ),
        }
        stream = response.stream
        if hasattr(response, "_content") or not isinstance(
            stream, httpx.AsyncByteStream
        ):
            # Body already in memory: the connection is free again.
            self.admission.release()
            return response
        # Hold the permit until the body is consumed and the response closed.
        response.stream = _ReleasingStream(stream, self.admission)
        return response

    async def __aenter__(self) -> "AdmittedTransport":
        await self.inner.__aenter__()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None = None,
        exc_value: BaseException | None = None,
        traceback: TracebackType | None = None,
    ) -> None:
        await self.inner.__aexit__(exc_type, exc_value, traceback)

    async def aclose(self) -> None:
        await self.inner.aclose()


def install_pool_admission(
    async_client: httpx.AsyncClient,
    httpx_args: Mapping[str, object] | None,
    *,
    overflow: PoolOverflowPolicy | None = None,
    wait_timeout_ms: int | None = None,
    timeout_configured: bool = True,
) -> AsyncPoolAdmission | None:
    """Wrap ``async_client``'s transports so admission is bounded to pool capacity.

    Capacity is the smallest ``max_connections`` across the client's actual
    transports (default and mounts, including a caller-supplied ``transport``).
    A transport that exposes no httpcore pool falls back to ``limits`` in
    ``httpx_args`` (httpx default 100). Returns the shared
    :class:`AsyncPoolAdmission`, or ``None`` when every pool is unbounded and
    nothing was installed.

    ``timeout_configured=False`` says the caller did not set a client timeout
    (the SDK passes ``timeout=None`` by default), so the admission deadline is
    :data:`DEFAULT_POOL_WAIT_TIMEOUT_S` rather than unbounded.
    """

    client = async_client
    mounts = client._mounts
    transports = [client._transport, *(t for t in mounts.values() if t is not None)]
    fallback = pool_capacity(httpx_args)
    capacities: list[int] = []
    for transport in transports:
        cap = transport_capacity(transport)
        if cap is _UNKNOWN:
            cap = fallback
        if isinstance(cap, int):
            capacities.append(cap)
    if not capacities:
        return None
    capacity = min(capacities)
    wait_timeout_s: float | None
    if wait_timeout_ms is not None:
        wait_timeout_s = wait_timeout_ms / 1000.0
    elif not timeout_configured:
        wait_timeout_s = DEFAULT_POOL_WAIT_TIMEOUT_S
    else:
        pool_timeout = async_client.timeout.pool
        wait_timeout_s = (
            float(pool_timeout) if isinstance(pool_timeout, (int, float)) else None
        )
    admission = AsyncPoolAdmission(
        capacity, overflow=overflow or "WAIT", wait_timeout_s=wait_timeout_s
    )
    # httpx keeps the default transport and per-proxy mounts on private attributes;
    # wrapping them in place keeps every other client setting (TLS, proxies, limits).
    client._transport = AdmittedTransport(client._transport, admission)
    client._mounts = {
        pattern: (AdmittedTransport(t, admission) if t is not None else None)
        for pattern, t in mounts.items()
    }
    return admission
