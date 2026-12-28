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
read, admission stays serialised. Before each request the bound is re-read from
the live connections, so a replacement for a closed or expired connection starts
serialised again. Overflow beyond the stream limit therefore waits in the SDK's
queue, honouring ``FAIL_FAST`` and the ``WAIT`` deadline, and counts in
``queued_ms``.

Mounts: each transport owns its own httpcore pool, so a stream limit applies only
to requests on the transport that negotiated it. Such a request needs room under
its transport's bound (the smallest across the origins it serves) and under the
client-wide capacity. One mount can therefore neither widen nor narrow another's
limit: an HTTP/2 mount limited to two streams does not queue or reject requests
on an HTTP/1.1 mount. Permits go to the oldest caller whose transport has room.

Each admitted response carries a :class:`CallTiming` in
``response.extensions["camunda_timing"]``: ``queued_ms`` (waiting for admission)
separate from ``server_ms`` (request sent until response headers received).
"""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import time
import weakref
from collections import deque
from collections.abc import AsyncIterator, Callable, Iterator, Mapping
from dataclasses import dataclass
from types import TracebackType
from typing import Literal, NamedTuple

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


def request_origin(request: httpx.Request) -> tuple[str, str, int]:
    """``(scheme, host, port)`` a request is dispatched to, as httpcore keys pools."""

    url = request.url
    port = url.port
    if port is None:
        port = 443 if url.scheme == "https" else 80
    return (url.scheme, url.raw_host.decode("ascii"), port)


def _serves_origin(connection: object, origin: tuple[str, str, int] | None) -> bool:
    """Whether a pooled connection carries ``origin``'s requests. Connections that
    cannot tell (no ``can_handle_request``) are assumed to serve every origin."""

    if origin is None:
        return True
    can_handle = getattr(connection, "can_handle_request", None)
    if not callable(can_handle):
        return True
    import httpcore

    scheme, host, port = origin
    try:
        return bool(
            can_handle(
                httpcore.Origin(scheme.encode("ascii"), host.encode("ascii"), port)
            )
        )
    except Exception:  # an unexpected connection shape: stay conservative
        return True


def _pooled_connections(
    transport: httpx.AsyncBaseTransport, origin: tuple[str, str, int] | None = None
) -> list[object]:
    pool = getattr(transport, "_pool", None)
    return [
        c
        for c in list(getattr(pool, "_connections", None) or ())
        if _serves_origin(c, origin)
    ]


def _open_connections(
    transport: httpx.AsyncBaseTransport, origin: tuple[str, str, int] | None = None
) -> list[object]:
    """The transport's pooled connections to ``origin`` (all when ``None``) that
    are open and unexpired, negotiated or not."""

    open_: list[object] = []
    for connection in _pooled_connections(transport, origin):
        is_closed = getattr(connection, "is_closed", None)
        has_expired = getattr(connection, "has_expired", None)
        if (callable(is_closed) and is_closed()) or (
            callable(has_expired) and has_expired()
        ):
            continue
        open_.append(connection)
    return open_


def _live_connections(
    transport: httpx.AsyncBaseTransport, origin: tuple[str, str, int] | None = None
) -> list[object]:
    """The transport's pooled connections to ``origin`` (all when ``None``) that
    are open, unexpired and negotiated."""

    live: list[object] = []
    for connection in _open_connections(transport, origin):
        inner = getattr(connection, "_connection", None)
        if inner is not None:
            live.append(inner)
    return live


def _has_unnegotiated_connection(
    transport: httpx.AsyncBaseTransport, origin: tuple[str, str, int] | None = None
) -> bool:
    """Whether an open, unexpired pooled connection is still negotiating. httpcore
    can place several requests on such a connection, so its unknown stream limit
    must keep admission conservative."""

    return any(
        getattr(c, "_connection", None) is None
        for c in _open_connections(transport, origin)
    )


def http2_stream_limit(
    transport: httpx.AsyncBaseTransport, origin: tuple[str, str, int] | None = None
) -> int | None:
    """Smallest concurrent-stream limit negotiated by the transport's live HTTP/2
    connections, or ``None`` when none can be read. Closed or expired connections
    are ignored: their replacement negotiates its own limit."""

    limits: list[int] = []
    for inner in _live_connections(transport, origin):
        if getattr(inner, "_max_streams_semaphore", None) is None:
            continue  # not an HTTP/2 connection, or not yet initialised
        is_available = getattr(inner, "is_available", None)
        if callable(is_available) and not is_available():
            continue  # draining (e.g. after GOAWAY): takes no new streams
        value = getattr(inner, "_max_streams", None)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 1:
            limits.append(value)
    return min(limits) if limits else None


def negotiated_bound(
    transport: httpx.AsyncBaseTransport,
    capacity: int,
    origin: tuple[str, str, int] | None = None,
) -> int:
    """Requests a stream-aware transport can carry right now without httpcore
    queueing them: the smallest live HTTP/2 stream limit, ``capacity`` when only
    live HTTP/1.1 connections are open, and 1 when nothing live has been
    negotiated yet (a new or replacement connection). With ``origin``, only that
    origin's connections count: another origin's capacity says nothing about it.

    This is deliberately conservative: when the limit cannot be read (e.g. behind
    an HTTP/2 forward proxy whose tunnelled connections httpcore does not expose
    the same way, or while a mount's connections expire and are replaced) the
    bound falls back to 1. Admission may then under-use the pool, but it never
    admits requests past a stream limit that would make them queue inside
    httpcore, outside the overflow policy and deadline."""

    if _has_unnegotiated_connection(transport, origin):
        return 1  # a connection still negotiating may settle on any stream limit
    streams = http2_stream_limit(transport, origin)
    if streams is not None:
        return min(streams, capacity)
    live = _live_connections(transport, origin)
    if live and all(
        type(c).__name__.endswith("HTTP11Connection")
        and getattr(c, "_max_streams_semaphore", None) is None
        for c in live
    ):
        return capacity
    return 1


class _Ticket(NamedTuple):
    """Arrival order of an acquisition, and the lane it draws its permit from."""

    seq: int
    lane: object = None


class _Lane:
    """Permits held by, and callers queued for, one transport."""

    def __init__(self) -> None:
        self.held = 0
        self.waiters: deque[tuple[_Ticket, asyncio.Future[bool]]] = deque()


class _AdmissionGate:
    """FIFO permit gate with an adjustable limit.

    Unlike ``asyncio.Semaphore``, a permit is counted as held the moment it is
    granted to a waiter (even before that waiter resumes), and every permit
    returned, including by a cancelled waiter, goes back through :meth:`release`.
    A grant therefore happens only while ``held < limit``, so shrinking the limit
    can never leave spendable permits above it.

    Every acquisition carries a ticket (its arrival order). The queue is kept in
    ticket order, so a caller that re-queues with its original ticket keeps its
    place; and when a shrink leaves more grants than the limit allows,
    :meth:`confirm` revokes the newest unconfirmed grants first, so older callers
    are never overtaken by newer ones.

    A ticket may name a *lane* (a transport) with its own limit, read through
    ``lane_limit``. Its permit needs room in the lane and under ``capacity``, the
    cap on permits held across all lanes. Lanes queue separately, so a full lane
    never blocks another; a permit goes to the oldest ticket among the lanes with
    room. A permit without a lane may be used on any transport, so it is held to
    ``limit`` and counts against every lane."""

    def __init__(
        self,
        limit: int,
        *,
        capacity: int | None = None,
        lane_limit: Callable[[object], int] | None = None,
    ) -> None:
        self._limit = limit
        self._capacity = capacity
        self._lane_limit = lane_limit
        #: Permits held in total, with or without a lane.
        self._held = 0
        self._next_seq = 0
        #: Callers queued without a lane.
        self._waiters: deque[tuple[_Ticket, asyncio.Future[bool]]] = deque()
        #: Lanes that hold permits or have queued callers.
        self._lanes: dict[object, _Lane] = {}
        #: Granted, not yet confirmed tickets -> whether the grant was revoked.
        self._granted: dict[_Ticket, bool] = {}
        #: Revoked tickets whose owners have not resumed yet -> their queue
        #: entry. A revoked grant re-enters the queue at once, in ticket order,
        #: so it keeps its place against later waiters and fresh arrivals.
        self._parked: dict[_Ticket, asyncio.Future[bool]] = {}

    @property
    def _value(self) -> int:
        """Free permits (``asyncio.Semaphore``-compatible view)."""
        return max(0, self._limit - self._held)

    def new_ticket(self, lane: object = None) -> _Ticket:
        ticket = _Ticket(self._next_seq, lane)
        self._next_seq += 1
        return ticket

    def _lane_headroom(self, lane: object) -> int:
        """Permits ``lane``'s own limit still allows; negative when it is exceeded."""

        if lane is None or self._lane_limit is None:
            return self._limit - self._held
        unassigned = self._held - sum(entry.held for entry in self._lanes.values())
        entry = self._lanes.get(lane)
        held = unassigned + (entry.held if entry is not None else 0)
        return self._lane_limit(lane) - held

    def at_capacity(self) -> bool:
        """Whether every permit across all lanes is held."""
        return self._capacity is not None and self._held >= self._capacity

    def _has_room(self, lane: object) -> bool:
        return not self.at_capacity() and self._lane_headroom(lane) > 0

    def _queue(self, lane: object) -> deque[tuple[_Ticket, asyncio.Future[bool]]]:
        """``lane``'s queue, without the settled callers at its head."""

        if lane is None:
            waiters = self._waiters
        else:
            entry = self._lanes.get(lane)
            if entry is None:
                return deque()
            waiters = entry.waiters
        while waiters and waiters[0][1].done():
            waiters.popleft()
        return waiters

    def _discard_idle_lane(self, lane: object) -> None:
        entry = self._lanes.get(lane)
        if entry is not None and entry.held == 0 and not entry.waiters:
            del self._lanes[lane]

    def _take(self, ticket: _Ticket) -> None:
        self._held += 1
        if ticket.lane is not None:
            self._lanes.setdefault(ticket.lane, _Lane()).held += 1
        self._granted[ticket] = False

    def _give_back(self, lane: object) -> None:
        self._held -= 1
        if lane is not None:
            self._lanes[lane].held -= 1
            self._discard_idle_lane(lane)

    def locked(self, lane: object = None) -> bool:
        return bool(self._queue(lane)) or not self._has_room(lane)

    def _enqueue(self, ticket: _Ticket, fut: "asyncio.Future[bool]") -> None:
        if ticket.lane is None:
            waiters = self._waiters
        else:
            waiters = self._lanes.setdefault(ticket.lane, _Lane()).waiters
        index = len(waiters)
        while index > 0 and waiters[index - 1][0].seq > ticket.seq:
            index -= 1
        waiters.insert(index, (ticket, fut))

    def _dequeue(self, ticket: _Ticket, fut: "asyncio.Future[bool]") -> None:
        """Remove a caller that gave up. Done eagerly, so cancelled waiters never
        accumulate behind a long-held head of the queue."""

        try:
            self._queue(ticket.lane).remove((ticket, fut))
        except ValueError:
            pass
        self._discard_idle_lane(ticket.lane)

    async def acquire(self, ticket: _Ticket | None = None) -> Literal[True]:
        if ticket is None:
            ticket = self.new_ticket()
        parked = self._parked.pop(ticket, None)
        if parked is not None:
            fut = parked  # already queued in its original position
        elif not self.locked(ticket.lane):
            self._take(ticket)
            return True
        else:
            fut = asyncio.get_running_loop().create_future()
            self._enqueue(ticket, fut)
        try:
            await fut
        except BaseException:
            if fut.done() and not fut.cancelled():
                self.cancel_grant(ticket)  # granted, then cancelled before resuming
            else:
                fut.cancel()
                self._dequeue(ticket, fut)
                self._wake()
            raise
        return True

    def confirm(self, ticket: _Ticket) -> bool:
        """Turn ``ticket``'s grant into a dispatch, if the limit still allows it.

        While more permits are held than the limit allows, the newest unconfirmed
        grant is revoked (its owner re-queues with its ticket when it resumes).
        Only grants that count against ``ticket``'s lane are considered.
        Returns ``False``, with the permit already returned, when ``ticket``'s own
        grant is revoked; the caller then re-queues with the same ticket."""

        lane = ticket.lane
        while self._lane_headroom(lane) < 0:
            pending = [
                t
                for t, revoked in self._granted.items()
                if not revoked and (lane is None or t.lane is None or t.lane is lane)
            ]
            if not pending:
                break
            newest = max(pending, key=lambda t: t.seq)
            self._granted[newest] = True
            # Re-queue the revoked grant now, so nothing queued or arriving
            # after it can take the permits it gave back.
            fut: asyncio.Future[bool] = asyncio.get_running_loop().create_future()
            self._enqueue(newest, fut)
            self._parked[newest] = fut
            self._give_back(newest.lane)
            if newest == ticket:
                break
        # A permit given back by a full lane may be what another lane waits for.
        self._wake()
        revoked = self._granted.pop(ticket, False)
        if not revoked:
            # Re-granted from its parked place before its owner resumed.
            self._parked.pop(ticket, None)
        return not revoked

    def drop_parked(self, ticket: _Ticket) -> None:
        """Give up a revoked ticket's queue place (its owner will not re-queue)."""

        fut = self._parked.pop(ticket, None)
        if fut is None:
            return
        if fut.done() and not fut.cancelled():
            self.cancel_grant(ticket)  # re-granted before the owner gave up
            return
        fut.cancel()
        self._dequeue(ticket, fut)
        self._wake()

    def cancel_grant(self, ticket: _Ticket | None = None) -> None:
        """Return an unconfirmed grant (a no-op for one already revoked)."""

        if ticket is not None and self._granted.pop(ticket, False):
            self.drop_parked(ticket)  # revoked: its permit is already back
            return
        if ticket is not None:
            self._parked.pop(ticket, None)  # re-granted: its queue entry is spent
        self.release(None if ticket is None else ticket.lane)

    def release(self, lane: object = None) -> None:
        self._give_back(lane)
        self._wake()

    def set_limit(self, limit: int) -> None:
        self._limit = limit
        self._wake()

    def _wake(self) -> None:
        while not self.at_capacity():
            ready = [
                queue
                for lane in (None, *self._lanes)
                if (queue := self._queue(lane)) and self._has_room(lane)
            ]
            if not ready:
                return
            ticket, fut = min(ready, key=lambda queue: queue[0][0].seq).popleft()
            self._take(ticket)
            fut.set_result(True)


class AsyncPoolAdmission:
    """Client-wide admission permits sized to the pool's wire capacity."""

    capacity: int
    overflow: PoolOverflowPolicy
    wait_timeout_s: float | None
    #: Whether the limit follows negotiated HTTP/2 stream capacity.
    stream_aware: bool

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
        self.overflow = overflow
        self.wait_timeout_s = wait_timeout_s
        self.stream_aware = stream_aware
        # Until a response shows what was negotiated, HTTP/2 is serialised.
        self._limit = 1 if stream_aware else capacity
        self._semaphore = _AdmissionGate(
            self._limit, capacity=capacity, lane_limit=self.limit_for
        )
        self._initial_limit = self._limit
        # Negotiated bounds per transport and origin, registered on dispatch; a
        # transport's limit is the minimum of its own.
        self._bounds: weakref.WeakKeyDictionary[object, dict[object, int]] = (
            weakref.WeakKeyDictionary()
        )
        self._in_flight = 0
        self._waiting = 0

    @property
    def limit(self) -> int:
        """Requests every transport can carry right now (``capacity``, or fewer over
        HTTP/2): the smallest limit of any transport. A transport's own requests
        are held to :meth:`limit_for` instead."""
        return self._limit

    def limit_for(self, owner: object) -> int:
        """Requests ``owner`` (one transport) may have in flight right now."""

        bounds = self._bounds.get(owner)
        return min(bounds.values()) if bounds else self._initial_limit

    def set_limit(self, limit: int) -> None:
        """Change how many permits taken without an ``owner`` may be in flight,
        between 1 and ``capacity``.

        Growing admits queued callers at once; shrinking admits nobody new until
        the requests already in flight drop below the new limit."""

        limit = max(1, min(limit, self.capacity))
        self._limit = limit
        self._semaphore.set_limit(limit)

    def set_bound(self, owner: object, bound: int, key: object = None) -> None:
        """Record the bound one transport can carry to one origin (``key``). The
        transport is held to the smallest bound across its origins; other
        transports are unaffected."""

        self._bounds.setdefault(owner, {})[key] = max(1, min(bound, self.capacity))
        self._refresh_limit()

    def bound_owners(self) -> list[object]:
        """Transports that currently hold a registered bound."""

        return list(self._bounds.keys())

    def forget_bound(self, owner: object, key: object = None) -> None:
        """Drop a bound that no longer constrains anything (no connection left)."""

        bounds = self._bounds.get(owner)
        if bounds is not None and bounds.pop(key, None) is not None:
            if not bounds:
                del self._bounds[owner]
            self._refresh_limit()

    def _refresh_limit(self) -> None:
        values = [b for bounds in self._bounds.values() for b in bounds.values()]
        self.set_limit(min(values) if values else self._initial_limit)

    def _overflow_limit(self, owner: object) -> int:
        """The limit that keeps ``owner``'s next request out, for error messages."""

        if owner is None:
            return self._limit
        return self.capacity if self._semaphore.at_capacity() else self.limit_for(owner)

    def _return_permit(self, ticket: _Ticket | None = None) -> None:
        self._semaphore.cancel_grant(ticket)

    @property
    def in_flight(self) -> int:
        """Requests currently admitted (holding a pool slot)."""
        return self._in_flight

    @property
    def waiting(self) -> int:
        """Requests currently waiting for admission."""
        return self._waiting

    def over_limit(self) -> bool:
        """Whether more permits are held than the current limit allows."""
        return self._semaphore._held > self._limit

    def withdraw(self) -> None:
        """Return a permit granted to a request that has not been sent."""
        self.release()

    async def acquire(
        self, request: httpx.Request | None = None, *, policy_at: float | None = None
    ) -> float | None:
        """Take one permit, applying the overflow policy when none is free.

        Returns the WAIT deadline (wall time) used, so a caller re-queueing the
        same request can pass it back as ``policy_at`` without resetting it."""

        return await self.admit(request, policy_at=policy_at)

    async def admit(
        self,
        request: httpx.Request | None = None,
        revalidate: Callable[[], None] | None = None,
        *,
        policy_at: float | None = None,
        owner: object = None,
    ) -> float | None:
        """Take one permit and confirm it against the limit at dispatch time.

        ``owner`` is the transport that will send the request: the permit is held
        to that transport's limit and must be released with the same ``owner``.
        Without one, the permit counts against every transport.

        ``revalidate`` runs once the permit is granted (e.g. to re-read the
        negotiated bound, which may have shrunk while the caller queued). If the
        admitted set then exceeds the limit, the newest unconfirmed grants are
        revoked first; a revoked caller re-queues in its original position under
        the same deadline, so FIFO order survives a shrink."""

        ticket = self._semaphore.new_ticket(owner)
        while True:
            try:
                policy_at = await self._acquire(request, policy_at, ticket)
            except BaseException:
                self._semaphore.drop_parked(ticket)
                raise
            if revalidate is not None:
                try:
                    revalidate()
                except BaseException:
                    self._in_flight -= 1
                    self._return_permit(ticket)
                    raise
            if self._semaphore.confirm(ticket):
                return policy_at
            self._in_flight -= 1  # revoked: its permit is already back

    async def _acquire(
        self, request: httpx.Request | None, policy_at: float | None, ticket: _Ticket
    ) -> float | None:
        deadlines = _admission_deadline.get()
        if any(d.remaining() <= 0 for d in deadlines):
            raise AdmissionDeadlineExceeded(
                "Caller deadline expired before the request was admitted",
                request=request,
            )
        if not self._semaphore.locked(ticket.lane):
            await self._semaphore.acquire(ticket)
            self._in_flight += 1
            return policy_at
        if self.overflow == "FAIL_FAST":
            raise PoolOverflowError(
                f"HTTP pool is at capacity ({self._overflow_limit(ticket.lane)} in flight); "
                "CAMUNDA_HTTP_POOL_OVERFLOW=FAIL_FAST",
                request=request,
            )
        policy_s = self._effective_wait_timeout(request)
        if policy_at is None and policy_s is not None:
            policy_at = live_clock.now() + policy_s
        self._waiting += 1
        try:
            outcome = await self._wait_for_permit(deadlines, policy_at, ticket)
        finally:
            self._waiting -= 1
        if outcome == "caller":
            raise AdmissionDeadlineExceeded(
                f"Caller deadline expired waiting for HTTP pool capacity "
                f"({self._overflow_limit(ticket.lane)} in flight)",
                request=request,
            )
        if outcome == "policy":
            raise PoolOverflowError(
                f"Timed out after {policy_s}s waiting for HTTP pool capacity "
                f"({self._overflow_limit(ticket.lane)} in flight)",
                request=request,
            )
        if any(d.remaining() <= 0 for d in deadlines):
            # A permit released before expiry can still resume us after it: the
            # caller's budget is spent, so hand the permit back instead of sending.
            self._return_permit(ticket)
            raise AdmissionDeadlineExceeded(
                "Caller deadline expired before the queued request was resumed",
                request=request,
            )
        if policy_at is not None and live_clock.now() >= policy_at:
            # Same race for the WAIT deadline: the loop resumed us only after it
            # passed, so hand the permit back and time out instead of sending.
            self._return_permit(ticket)
            raise PoolOverflowError(
                f"Timed out after {policy_s}s waiting for HTTP pool capacity "
                f"({self._overflow_limit(ticket.lane)} in flight)",
                request=request,
            )
        self._in_flight += 1
        return policy_at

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
        ticket: _Ticket | None = None,
    ) -> Literal["acquired", "caller", "policy"]:
        """Wait for a permit, racing the policy deadline ``policy_at`` (wall time) and every caller
        deadline (each on its own clock). Returns which finished first; on a timeout
        or an exception (including cancellation) no permit is held.

        Injected clocks are only *read* here, never slept on: sleeping on a
        ``ManualClock`` (auto-advance) or an ``EngineClock`` would move time forward
        and expire the deadline instead of waiting for capacity. Their deadlines are
        re-checked on a short wall-time poll instead."""

        injected = any(d.clock is not live_clock for d in deadlines)
        acquire = asyncio.ensure_future(
            self._semaphore.acquire()
            if ticket is None
            else self._semaphore.acquire(ticket)
        )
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
            if await self._abandon(acquire, ticket):
                self._return_permit(ticket)  # acquired while we were cancelled
            raise
        if await self._abandon(acquire, ticket):
            return "acquired"  # won the race while timing out: keep the permit
        error = None if acquire.cancelled() else acquire.exception()
        if error is not None:
            raise error  # a failed acquisition surfaces, never a silent timeout
        return outcome

    async def _abandon(
        self, acquire: "asyncio.Future[Literal[True]]", ticket: _Ticket | None = None
    ) -> bool:
        """Cancel a pending acquisition; return whether it holds a permit anyway."""
        if not acquire.done():
            acquire.cancel()
            try:
                await asyncio.wait({acquire})
            except asyncio.CancelledError:
                # asyncio.wait never raises the child's cancellation, so this is the
                # caller's own: propagate it, and return a permit the abandoned
                # acquisition may still take once it settles.
                acquire.add_done_callback(
                    lambda done: self._release_if_acquired(done, ticket)
                )
                raise
        return (
            acquire.done() and not acquire.cancelled() and acquire.exception() is None
        )

    def _release_if_acquired(
        self, acquire: "asyncio.Future[Literal[True]]", ticket: _Ticket | None = None
    ) -> None:
        if not acquire.cancelled() and acquire.exception() is None:
            self._return_permit(ticket)

    def release(self, owner: object = None) -> None:
        """Return one permit, taken for ``owner``."""

        self._in_flight -= 1
        self._semaphore.release(owner)


class _ReleasingStream(httpx.AsyncByteStream):
    """Response stream that returns its admission permit once, when closed."""

    def __init__(
        self,
        inner: httpx.AsyncByteStream,
        admission: AsyncPoolAdmission,
        on_done: Callable[[], None] | None = None,
        owner: object = None,
    ) -> None:
        self._inner = inner
        self._owner = owner
        self._admission: AsyncPoolAdmission | None = admission
        self._on_done = on_done

    def __aiter__(self) -> AsyncIterator[bytes]:
        return self._inner.__aiter__()

    async def aclose(self) -> None:
        try:
            await self._inner.aclose()
        finally:
            admission, self._admission = self._admission, None
            if admission is not None:
                admission.release(self._owner)
                if self._on_done is not None:
                    self._on_done()


class AdmittedTransport(httpx.AsyncBaseTransport):
    """Transport wrapper that admits requests through an :class:`AsyncPoolAdmission`."""

    inner: httpx.AsyncBaseTransport
    admission: AsyncPoolAdmission
    #: Whether this transport's bound follows negotiated HTTP/2 streams.
    stream_aware: bool

    def __init__(
        self,
        inner: httpx.AsyncBaseTransport,
        admission: AsyncPoolAdmission,
        *,
        stream_aware: bool | None = None,
    ) -> None:
        self.inner = inner
        self.admission = admission
        self.stream_aware = (
            admission.stream_aware if stream_aware is None else stream_aware
        )
        #: What this transport's permits are held to: its own bound when HTTP/2 is
        #: possible on some mount, else only the shared capacity.
        self._owner = self if admission.stream_aware else None
        # Bounds are registered on first dispatch, not here: a transport that never
        # carries a request must not pin the client-wide minimum.
        #: Queued or in-flight requests per origin; their bounds must be kept.
        self._active: dict[tuple[str, str, int], int] = {}
        #: Origins this transport has registered a bound for.
        self._bound_origins: set[tuple[str, str, int]] = set()

    def _enter(self, origin: tuple[str, str, int]) -> None:
        self._active[origin] = self._active.get(origin, 0) + 1

    def _leave(self, origin: tuple[str, str, int]) -> None:
        remaining = self._active.get(origin, 0) - 1
        if remaining > 0:
            self._active[origin] = remaining
            return
        self._active.pop(origin, None)
        # An origin that never got (or no longer has) a connection constrains
        # nothing once its last request is gone, e.g. a first request that
        # failed or was rejected before connecting.
        if self.stream_aware and not _live_connections(self.inner, origin):
            self.admission.forget_bound(self, origin)
            self._bound_origins.discard(origin)

    def _register_bound(self, origin: tuple[str, str, int]) -> None:
        if not self.admission.stream_aware:
            return
        if not self.stream_aware:
            # A constant bound, independent of the origin: one key, never one per
            # origin, so it does not grow with the client's origin history.
            self.admission.set_bound(self, self.admission.capacity)
        else:
            # Re-read this origin's live connections before admission: a new
            # origin, or a replacement for a closed or expired connection, has not
            # negotiated yet, so it must not inherit another connection's stream
            # limit. Done before pruning, so pruning never wakes waiters past a
            # stale bound.
            self.admission.set_bound(
                self,
                negotiated_bound(self.inner, self.admission.capacity, origin),
                origin,
            )
            self._bound_origins.add(origin)
        # Origins with no pooled connection and no queued or in-flight request no
        # longer constrain anything, on this transport or any other mount sharing
        # the admission. An origin still awaiting its first connection keeps its
        # bound, or its queued requests would be admitted past it. Other mounts'
        # stale bounds cannot cap this one; pruning them keeps ``limit`` current.
        for owner in self.admission.bound_owners():
            if isinstance(owner, AdmittedTransport):
                owner._prune_idle_bounds(origin if owner is self else None)

    def _prune_idle_bounds(self, keep: tuple[str, str, int] | None = None) -> None:
        """Forget bounds of origins with no request and no pooled connection."""

        for key in list(self._bound_origins):
            if key != keep and key not in self._active:
                # Only live connections count: httpcore keeps expired
                # entries until its own pool's next cleanup.
                if not _live_connections(self.inner, key):
                    self.admission.forget_bound(self, key)
                    self._bound_origins.discard(key)

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        start = time.perf_counter()
        origin = request_origin(request)
        self._enter(origin)
        try:
            self._register_bound(origin)
            # A queued caller resumes on the bound read when it queued; the
            # connection may have changed meanwhile. Re-read it on admission; if
            # the admitted set then exceeds it, the newest grants re-queue.
            await self.admission.admit(
                request, lambda: self._register_bound(origin), owner=self._owner
            )
        except BaseException:
            self._leave(origin)
            raise
        sent = time.perf_counter()
        try:
            response = await self.inner.handle_async_request(request)
        except BaseException:
            self.admission.release(self._owner)
            self._leave(origin)
            raise
        done = time.perf_counter()
        if self.stream_aware:
            self._follow_negotiated_capacity(response, origin)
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
            self.admission.release(self._owner)
            self._leave(origin)
            return response
        # Hold the permit until the body is consumed and the response closed.
        response.stream = _ReleasingStream(
            stream, self.admission, lambda: self._leave(origin), self._owner
        )
        return response

    def _follow_negotiated_capacity(
        self, response: httpx.Response, origin: tuple[str, str, int]
    ) -> None:
        version = response.extensions.get("http_version")
        if version == b"HTTP/2":
            streams = http2_stream_limit(self.inner, origin)
            self.admission.set_bound(
                self, streams if streams is not None else 1, origin
            )
        elif isinstance(version, bytes) and version.startswith(b"HTTP/1"):
            self.admission.set_bound(self, self.admission.capacity, origin)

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

    def _h2(transport: httpx.AsyncBaseTransport) -> bool:
        enabled = http2_enabled(transport)
        return bool((httpx_args or {}).get("http2")) if enabled is None else enabled

    stream_aware = any(_h2(t) for t in transports)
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
    # A transport mounted under several patterns is wrapped once: its pool, and so
    # its stream limit, is shared by all of them.
    wrapped = {
        id(t): AdmittedTransport(t, admission, stream_aware=_h2(t)) for t in transports
    }
    client._transport = wrapped[id(client._transport)]
    client._mounts = {
        pattern: wrapped[id(t)] if t is not None else None
        for pattern, t in mounts.items()
    }
    return admission


#: Alias kept for callers of the FIFO permit primitive introduced on main
#: (#689); :class:`_AdmissionGate` provides the same FIFO hand-off.
_FifoPermits = _AdmissionGate
