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

HTTP/2 stream limits: httpcore multiplexes every request to an origin over one
HTTP/2 connection and makes requests beyond the server's
``SETTINGS_MAX_CONCURRENT_STREAMS`` wait on a per-connection semaphore, outside
this admission. So when HTTP/2 is enabled, admission starts serialised (limit 1)
until a response shows what was negotiated. An HTTP/1.1 response restores the
full capacity; an HTTP/2 response sets the limit to the smaller of the capacity
and the stream limit the connection negotiated, re-read after every HTTP/2
response so a later SETTINGS change is followed. If the stream limit cannot be
read, admission stays serialised. Overflow beyond the stream limit therefore
waits in the SDK's queue, honouring ``FAIL_FAST`` and the ``WAIT`` deadline, and
counts in ``queued_ms``.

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

from .clock import Clock, live_clock

PoolOverflowPolicy = Literal["WAIT", "FAIL_FAST"]

#: httpx's default ``max_connections``.
DEFAULT_MAX_CONNECTIONS = 100
#: Admission deadline when no wait timeout and no httpx timeout were configured
#: (httpx's own default pool timeout).
DEFAULT_POOL_WAIT_TIMEOUT_S = 5.0

TIMING_EXTENSION = "camunda_timing"

#: Wall-time interval at which an admission wait re-reads an injected clock.
_INJECTED_CLOCK_POLL_S = 0.005


class PoolOverflowError(httpx.PoolTimeout):
    """No pool capacity was free within the overflow policy's limit."""


class AdmissionDeadlineExceeded(PoolOverflowError):
    """The caller's own deadline (e.g. ``ConsistencyOptions.wait_up_to_ms``) ran out
    before the request was admitted, so it was never sent."""


@dataclass(frozen=True)
class _CallerDeadline:
    """Absolute instant on ``clock`` by which the current call must be admitted."""

    at: float
    clock: Clock

    def remaining(self) -> float:
        return self.at - self.clock.now()


#: Caller deadlines set by callers with their own budget (the eventual-consistency
#: poller), each measured on the caller's own clock so an injected clock
#: (``ManualClock``, ``EngineClock``) governs admission expiry too.
_admission_deadline: contextvars.ContextVar[tuple[_CallerDeadline, ...]] = (
    contextvars.ContextVar("camunda_admission_deadline", default=())
)


@contextlib.contextmanager
def admission_deadline(
    remaining_s: float, *, clock: Clock | None = None
) -> Iterator[None]:
    """Bound admission waits inside this block to ``remaining_s`` seconds from now.

    ``clock`` is the clock the caller measures its budget on (default: the live
    clock); expiry and the wait both follow it. Nested deadlines all apply, so the
    earliest one wins. A request that cannot be admitted in time raises
    :class:`AdmissionDeadlineExceeded` and is never sent.
    """

    c = clock if clock is not None else live_clock
    deadline = _CallerDeadline(c.now() + max(0.0, remaining_s), c)
    token = _admission_deadline.set((*_admission_deadline.get(), deadline))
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


def http2_enabled(transport: httpx.AsyncBaseTransport) -> bool | None:
    """Whether a transport's httpcore pool may negotiate HTTP/2, or ``None`` when
    the transport does not expose one."""

    pool = getattr(transport, "_pool", None)
    value = getattr(pool, "_http2", None)
    return value if isinstance(value, bool) else None


def http2_stream_limit(transport: httpx.AsyncBaseTransport) -> int | None:
    """Smallest concurrent-stream limit negotiated by the transport's open HTTP/2
    connections, or ``None`` when none can be read."""

    pool = getattr(transport, "_pool", None)
    limits: list[int] = []
    for connection in list(getattr(pool, "_connections", None) or ()):
        inner = getattr(connection, "_connection", None)
        if getattr(inner, "_max_streams_semaphore", None) is None:
            continue  # not an HTTP/2 connection, or not yet initialised
        value = getattr(inner, "_max_streams", None)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
            limits.append(value)
    return min(limits) if limits else None


class AsyncPoolAdmission:
    """Client-wide admission permits sized to the pool's wire capacity."""

    def __init__(
        self,
        capacity: int,
        *,
        overflow: PoolOverflowPolicy = "WAIT",
        wait_timeout_s: float | None = None,
        stream_aware: bool = False,
    ) -> None:
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.overflow: PoolOverflowPolicy = overflow
        self.wait_timeout_s = wait_timeout_s
        #: Whether the limit follows negotiated HTTP/2 stream capacity.
        self.stream_aware = stream_aware
        # Until a response shows what was negotiated, HTTP/2 is serialised.
        self._limit = 1 if stream_aware else capacity
        self._semaphore = asyncio.Semaphore(self._limit)
        # Permits to withhold on release after the limit shrank below in-flight.
        self._debt = 0
        self._in_flight = 0
        self._waiting = 0

    @property
    def limit(self) -> int:
        """Requests admitted at once right now (``capacity``, or fewer over HTTP/2)."""
        return self._limit

    def set_limit(self, limit: int) -> None:
        """Change how many requests may be in flight, between 1 and ``capacity``.

        Growing hands out permits at once; shrinking takes free permits now and
        withholds the rest as in-flight requests complete."""

        limit = max(1, min(limit, self.capacity))
        delta = limit - self._limit
        self._limit = limit
        if delta > 0:
            repaid = min(self._debt, delta)
            self._debt -= repaid
            for _ in range(delta - repaid):
                self._semaphore.release()
        elif delta < 0:
            self._debt -= delta
            # Not locked means free permits and no waiters: take them back now.
            while self._debt and not self._semaphore.locked():
                self._semaphore._value -= 1
                self._debt -= 1

    def _return_permit(self) -> None:
        if self._debt:
            self._debt -= 1
        else:
            self._semaphore.release()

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

        deadlines = _admission_deadline.get()
        if any(d.remaining() <= 0 for d in deadlines):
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
                f"HTTP pool is at capacity ({self._limit} in flight); "
                "CAMUNDA_HTTP_POOL_OVERFLOW=FAIL_FAST",
                request=request,
            )
        policy_s = self._effective_wait_timeout(request)
        policy_at = None if policy_s is None else live_clock.now() + policy_s
        self._waiting += 1
        try:
            outcome = await self._wait_for_permit(deadlines, policy_at)
        finally:
            self._waiting -= 1
        if outcome == "caller":
            raise AdmissionDeadlineExceeded(
                f"Caller deadline expired waiting for HTTP pool capacity "
                f"({self._limit} in flight)",
                request=request,
            )
        if outcome == "policy":
            raise PoolOverflowError(
                f"Timed out after {policy_s}s waiting for HTTP pool capacity "
                f"({self._limit} in flight)",
                request=request,
            )
        if any(d.remaining() <= 0 for d in deadlines):
            # A permit released before expiry can still resume us after it: the
            # caller's budget is spent, so hand the permit back instead of sending.
            self._return_permit()
            raise AdmissionDeadlineExceeded(
                "Caller deadline expired before the queued request was resumed",
                request=request,
            )
        if policy_at is not None and live_clock.now() >= policy_at:
            # Same race for the WAIT deadline: the loop resumed us only after it
            # passed, so hand the permit back and time out instead of sending.
            self._return_permit()
            raise PoolOverflowError(
                f"Timed out after {policy_s}s waiting for HTTP pool capacity "
                f"({self._limit} in flight)",
                request=request,
            )
        self._in_flight += 1

    def _effective_wait_timeout(self, request: httpx.Request | None) -> float | None:
        """The admission deadline for ``request``: the smaller of the deadline set at
        install time and the request's own ``pool`` timeout. httpx stamps the client's
        current timeout on each request, so a later ``client.with_timeout()`` (or a
        per-request timeout) shortens admission too and never waits past it."""

        initial = self.wait_timeout_s
        if request is None:
            return initial
        timeout = request.extensions.get("timeout")
        pool = timeout.get("pool") if isinstance(timeout, dict) else None
        if not isinstance(pool, (int, float)) or isinstance(pool, bool):
            return initial
        pool_s = max(0.0, float(pool))
        return pool_s if initial is None else min(initial, pool_s)

    async def _wait_for_permit(
        self,
        deadlines: tuple[_CallerDeadline, ...],
        policy_at: float | None = None,
    ) -> Literal["acquired", "caller", "policy"]:
        """Wait for a permit, racing the policy deadline ``policy_at`` (wall time) and every caller
        deadline (each on its own clock). Returns which finished first; on a timeout
        or an exception (including cancellation) no permit is held.

        Injected clocks are only *read* here, never slept on: sleeping on a
        ``ManualClock`` (auto-advance) or an ``EngineClock`` would move time forward
        and expire the deadline instead of waiting for capacity. Their deadlines are
        re-checked on a short wall-time poll instead."""

        injected = any(d.clock is not live_clock for d in deadlines)
        acquire = asyncio.ensure_future(self._semaphore.acquire())
        try:
            while True:
                if acquire.done():
                    acquire.result()  # a failed acquisition raises, never admits
                    return "acquired"
                if any(d.remaining() <= 0 for d in deadlines):
                    outcome: Literal["caller", "policy"] = "caller"
                    break
                if policy_at is not None and live_clock.now() >= policy_at:
                    outcome = "policy"
                    break
                bounds = [
                    max(0.0, d.remaining()) for d in deadlines if d.clock is live_clock
                ]
                if policy_at is not None:
                    bounds.append(max(0.0, policy_at - live_clock.now()))
                if injected:
                    bounds.append(_INJECTED_CLOCK_POLL_S)
                await asyncio.wait({acquire}, timeout=min(bounds) if bounds else None)
        except BaseException:
            if await self._abandon(acquire):
                self._return_permit()  # acquired while we were cancelled
            raise
        if await self._abandon(acquire):
            return "acquired"  # won the race while timing out: keep the permit
        error = None if acquire.cancelled() else acquire.exception()
        if error is not None:
            raise error  # a failed acquisition surfaces, never a silent timeout
        return outcome

    async def _abandon(self, acquire: "asyncio.Future[Literal[True]]") -> bool:
        """Cancel a pending acquisition; return whether it holds a permit anyway."""
        if not acquire.done():
            acquire.cancel()
            try:
                await asyncio.wait({acquire})
            except asyncio.CancelledError:
                # asyncio.wait never raises the child's cancellation, so this is the
                # caller's own: propagate it, and return a permit the abandoned
                # acquisition may still take once it settles.
                acquire.add_done_callback(self._release_if_acquired)
                raise
        return (
            acquire.done() and not acquire.cancelled() and acquire.exception() is None
        )

    def _release_if_acquired(self, acquire: "asyncio.Future[Literal[True]]") -> None:
        if not acquire.cancelled() and acquire.exception() is None:
            self._return_permit()

    def release(self) -> None:
        """Return one permit."""

        self._in_flight -= 1
        self._return_permit()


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
        if self.admission.stream_aware:
            self._follow_negotiated_capacity(response)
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

    def _follow_negotiated_capacity(self, response: httpx.Response) -> None:
        version = response.extensions.get("http_version")
        if version == b"HTTP/2":
            streams = http2_stream_limit(self.inner)
            self.admission.set_limit(streams if streams is not None else 1)
        elif isinstance(version, bytes) and version.startswith(b"HTTP/1"):
            self.admission.set_limit(self.admission.capacity)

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
    stream_aware = False
    for transport in transports:
        enabled = http2_enabled(transport)
        if enabled is None:
            enabled = bool((httpx_args or {}).get("http2"))
        stream_aware = stream_aware or enabled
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
        capacity,
        overflow=overflow or "WAIT",
        wait_timeout_s=wait_timeout_s,
        stream_aware=stream_aware,
    )
    # httpx keeps the default transport and per-proxy mounts on private attributes;
    # wrapping them in place keeps every other client setting (TLS, proxies, limits).
    client._transport = AdmittedTransport(client._transport, admission)
    client._mounts = {
        pattern: (AdmittedTransport(t, admission) if t is not None else None)
        for pattern, t in mounts.items()
    }
    return admission
