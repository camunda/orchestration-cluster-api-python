"""Adaptive semaphore-based global backpressure controller.

Escalates on broker backpressure signals, throttles initiating operations.
Exempt operations (e.g., job completion/failure) bypass acquire.

Two profiles:
- BALANCED (default): adaptive gating with AIMD-style recovery
- LEGACY: observe-only, record severity but never gate

Ported from the TypeScript SDK implementation.
"""

from __future__ import annotations

import contextlib

import asyncio
import threading
import weakref
from typing import Literal, TypedDict

from . import contract_kernel as kernel
from .clock import Clock, live_clock
from .logging import SdkLogger

BackpressureSeverity = Literal["healthy", "soft", "severe"]
BackpressureProfile = Literal["BALANCED", "LEGACY"]


class BackpressureState(TypedDict):
    severity: BackpressureSeverity
    consecutive: int
    permits_max: int | None
    permits_current: int
    waiters: int
    backoff_ms: int


# Exempt methods that should bypass gating (drain work / complete execution).
EXEMPT_METHODS: frozenset[str] = frozenset(
    {
        "complete_job",
        "fail_job",
        "throw_job_error",
        "complete_user_task",
    }
)

# BALANCED profile defaults (matching TypeScript SDK).
_INITIAL_MAX: int = 16
_FLOOR: int = 1
# Soft / severe scale-down (7/10, 1/2) and healthy growth (3/2) are the integer ratios of
# contract_kernel.make_http_gate (ceil of the same products as the JS 0.7 / 0.5 / 1.5).
_RECOVERY_INTERVAL_S: float = 1.0
_RECOVERY_STEP: int = 1
_SEVERE_THRESHOLD: int = 3
_DECAY_QUIET_S: float = 2.0
_MAX_WAITERS: int = 1000
_UNLIMITED_AFTER_HEALTHY_S: float = 30.0

# Backoff-at-floor: rate-limit when concurrency can't drop further.
_BACKOFF_INITIAL_S: float = 0.025  # 25ms initial delay
_BACKOFF_MAX_S: float = 2.0  # ceiling
_BACKOFF_ESCALATE: float = 2.0  # double on each 429 at floor


class BackpressureQueueFull(Exception):
    """Raised when the waiter queue is at capacity."""


def is_backpressure_response(status_code: int, body: str | None = None) -> bool:
    """Return True if the HTTP response signals cluster backpressure."""
    if status_code == 429:
        return True
    if status_code == 503:
        if body and "RESOURCE_EXHAUSTED" in body:
            return True
        # Treat bare 503 as backpressure (matches TS SDK behaviour).
        if not body:
            return True
    if status_code == 500 and body and "RESOURCE_EXHAUSTED" in body:
        return True
    return False


def is_backpressure_error(exc: Exception) -> bool:
    """Check if an exception represents a backpressure signal.

    Works with any exception that has ``status_code`` (int) and ``content`` (bytes)
    attributes — in particular the SDK's ``ApiError`` family.
    """
    status_code = getattr(exc, "status_code", None)
    if status_code is None:
        return False
    content = getattr(exc, "content", None)
    body = content.decode(errors="ignore") if isinstance(content, bytes) else None
    return is_backpressure_response(status_code, body)


def _now_ms(clock: Clock) -> int:
    """The clock as the kernel's wrapping ``0 .. GATE_MS_LAST`` millisecond counter."""
    return int(clock.now() * 1000) % (kernel.GATE_MS_LAST + 1)


class _Slot:
    """One counted acquisition's place in the substitution chain, independent of the
    lifetime of its public token. ``token`` is set while the permit is live; once it is
    displaced, ``rest`` names the other permits its stand-in could have owned."""

    __slots__ = ("rest", "token")

    def __init__(self, token: kernel.PermitToken) -> None:
        self.token: kernel.PermitToken | None = token
        self.rest: list[_Slot] | None = None


class _GateAdapter:
    """Lock-free adapter state shared by both managers: the kernel's HTTP permit gate plus
    the adapter-only backoff-at-floor delay. Callers hold their own lock.

    Every permit decision is the contract kernel's (``contract_kernel.acquire_permit``,
    ``release_permit``, ``on_http_backpressure``, ``on_http_healthy``; issue #517). The
    worker's activation slots are a separate kernel machine and never share this counter.
    """

    def __init__(self, observe_only: bool, logger: SdkLogger | None) -> None:
        self.gate: kernel.HttpGateState = kernel.make_http_gate(
            observe_only=observe_only,
            bootstrap=_INITIAL_MAX,
            floor=_FLOOR,
            severe_threshold=_SEVERE_THRESHOLD,
            recovery_interval=round(_RECOVERY_INTERVAL_S * 1000),
            recovery_step=_RECOVERY_STEP,
            decay_quiet_ms=round(_DECAY_QUIET_S * 1000),
            unlimited_after_ms=round(_UNLIMITED_AFTER_HEALTHY_S * 1000),
        )
        self.waiters: int = 0
        # Live counted tokens by identity, each with its substitution slot. The kernel
        # returns a fresh spent token on release but the caller keeps the original, so a
        # repeated release of the same token would free a permit another acquisition still
        # holds. Each acquisition gets its own token object; releasing one not in this map
        # (already spent, or foreign) is a no-op.
        self._live: dict[int, tuple[kernel.PermitToken, _Slot]] = {}
        # Tokens freed on behalf of a different holder (by a tokenless release(), or as the
        # stand-in for an earlier substitution). Each slot names the permits that holder
        # could really own: those live at substitution time. When such a token's real owner
        # later releases it, free one of those candidates that is still live -- never a
        # permit acquired afterwards -- and record that one as displaced too, so the chain
        # never strands a permit. The chain is held by internal slots, not by the public
        # tokens: an owner discarding its token only drops this map's entry for it (nobody
        # can release it again), while slots still referenced by another entry survive.
        self._substituted: dict[int, tuple[weakref.ref[kernel.PermitToken], _Slot]] = {}
        # Backoff-at-floor: rate-limit when at concurrency floor + severe. Sleep policy
        # stays in the adapter; the floor and severity it reads are the kernel's.
        self.backoff_s: float = 0.0
        self._logger = logger

    @property
    def gated(self) -> bool:
        """Whether acquire can block (the gate is capped and not observe-only)."""
        return not (self.gate.observe_only or self.gate.unlimited)

    def state(self) -> BackpressureState:
        g = self.gate
        return {
            "severity": g.severity,
            "consecutive": g.consecutive,
            "permits_max": None if g.unlimited else g.permits_max,
            # Carried permits (taken before capping, or under another generation)
            # still consume capacity, so report the kernel's total.
            "permits_current": kernel.gate_snapshot(g).in_flight,
            "waiters": self.waiters,
            "backoff_ms": round(self.backoff_s * 1000),
        }

    def try_acquire(self) -> kernel.PermitToken | None:
        if self.gate.observe_only:
            # LEGACY never gates: hand out an uncounted token so no outstanding limit applies.
            return kernel.PermitToken(counted=False, generation=self.gate.generation)
        acquired, token, self.gate = kernel.acquire_permit(self.gate)
        if not acquired:
            return None
        self._live[id(token)] = (token, _Slot(token))
        return token

    def _is_live(self, token: kernel.PermitToken | None) -> bool:
        if token is None:
            return False
        entry = self._live.get(id(token))
        return entry is not None and entry[0] is token

    def _displace_live(self, candidates: list[_Slot]) -> kernel.PermitToken | None:
        """Free one live permit from ``candidates`` on another caller's behalf, preferring
        the current generation, and remember it as displaced with the remaining candidates.
        ``None`` when no candidate is live."""
        live = [s for s in candidates if s.token is not None]
        if not live:
            return None
        gen = self.gate.generation
        pairs = [(s, s.token) for s in live if s.token is not None]
        slot, token = next(((s, t) for s, t in pairs if t.generation == gen), pairs[0])
        key = id(token)
        del self._live[key]
        slot.token = None
        slot.rest = [s for s in live if s is not slot]

        def _forget(ref: weakref.ref[kernel.PermitToken], key: int = key) -> None:
            entry = self._substituted.get(key)
            if entry is not None and entry[0] is ref:
                del self._substituted[key]

        self._substituted[key] = (weakref.ref(token, _forget), slot)
        return token

    @staticmethod
    def _resolve_candidates(slots: list[_Slot]) -> list[_Slot]:
        """Expand candidates transitively: a candidate that was itself displaced stands for
        the permits its slot still names, so the chain is never lost -- even when that
        candidate's owner has discarded its token. Followed slots are left in place: their
        owners may still have a release to make."""
        out: list[_Slot] = []
        stack = list(reversed(slots))
        seen: set[int] = set()
        while stack:
            s = stack.pop()
            if id(s) in seen:
                continue
            seen.add(id(s))
            if s.token is not None:
                out.append(s)
            elif s.rest is not None:
                stack.extend(reversed(s.rest))
        return out

    def release(self, token: kernel.PermitToken | None) -> None:
        if token is None:
            # A caller without a token releases one live permit; with none live it is a no-op.
            token = self._displace_live([s for _, s in self._live.values()])
            if token is None:
                return
        elif not token.counted:
            return
        elif self._is_live(token):
            _, slot = self._live.pop(id(token))
            slot.token = None  # released directly: stands for nothing any more
        else:
            entry = self._substituted.get(id(token))
            if entry is None or entry[0]() is not token:
                return  # already released (or not ours): never free another holder's permit
            # This token was already freed for another caller; its owner's release now
            # frees the permit that caller still held, if it is still held.
            del self._substituted[id(token)]
            slot = entry[1]
            rest, slot.rest = (
                slot.rest or [],
                None,
            )  # debt settled; moved to the new stand-in
            token = self._displace_live(self._resolve_candidates(rest))
            if token is None:
                return
        _, self.gate = kernel.release_permit(self.gate, token)

    def on_backpressure(self, now_ms: int) -> None:
        prev = self.gate
        self.gate = kernel.on_http_backpressure(prev, now_ms)
        g = self.gate
        if not g.observe_only and (prev.unlimited or g.permits_max < prev.permits_max):
            self.log_debug("bp.permits.scale", {"max": kernel.gate_permits_max(g)})
        if (
            not g.observe_only
            and not g.unlimited
            and g.permits_max <= g.floor
            and g.severity == "severe"
        ):
            if self.backoff_s == 0.0:
                self.backoff_s = _BACKOFF_INITIAL_S
            else:
                self.backoff_s = min(_BACKOFF_MAX_S, self.backoff_s * _BACKOFF_ESCALATE)
            self.log_debug(
                "bp.backoff.escalate", {"delay_ms": round(self.backoff_s * 1000)}
            )
        if g.severity != prev.severity:
            self.log_severity(prev.severity, g.severity)

    def on_healthy(self, now_ms: int) -> bool:
        """Apply a healthy hint; returns whether capacity grew (wake waiters)."""
        # Reset backoff immediately on success — server has capacity.
        self.backoff_s = 0.0
        prev = self.gate
        self.gate = kernel.on_http_healthy(prev, now_ms)
        g = self.gate
        if g.severity != prev.severity:
            self.log_severity(prev.severity, g.severity)
        if g.unlimited and not prev.unlimited:
            self.log_debug("bp.permits.unlimited", {"reason": "sustained-healthy"})
            return True
        if g.permits_max > prev.permits_max:
            self.log_debug("bp.permits.recover", {"max": g.permits_max})
            return True
        return False

    def log_severity(self, prev: str, curr: str) -> None:
        if self._logger is None:
            return
        entering_unhealthy = prev == "healthy" and curr != "healthy"
        recovering = prev != "healthy" and curr == "healthy"
        if entering_unhealthy or recovering:
            self._logger.info(f"bp.state.change from={prev} to={curr}")
        else:
            self._logger.debug(f"bp.state.change from={prev} to={curr}")

    def log_debug(self, event: str, data: dict[str, object]) -> None:
        if self._logger is None:
            return
        self._logger.debug(f"{event} {data}")


def _queue_full() -> BackpressureQueueFull:
    return BackpressureQueueFull(
        f"Backpressure waiter queue full ({_MAX_WAITERS}). "
        "Rejecting to prevent unbounded memory growth."
    )


class BackpressureManager:
    """Thread-safe adaptive backpressure manager for the sync CamundaClient.

    The permit arithmetic is the contract kernel's HTTP permit gate; this class adds the
    lock, the waiter queue and the backoff sleep. ``acquire()`` returns a permit token;
    pass it back to ``release()``.
    """

    def __init__(
        self,
        *,
        profile: BackpressureProfile = "BALANCED",
        logger: SdkLogger | None = None,
        clock: Clock | None = None,
    ) -> None:
        self._clock: Clock = clock if clock is not None else live_clock
        self._lock = threading.Lock()
        self._condition = threading.Condition(self._lock)
        self._observe_only = profile == "LEGACY"
        self._adapter = _GateAdapter(self._observe_only, logger)

    @property
    def _waiters(self) -> int:
        return self._adapter.waiters

    @_waiters.setter
    def _waiters(self, value: int) -> None:
        self._adapter.waiters = value

    @property
    def severity(self) -> BackpressureSeverity:
        return self._adapter.gate.severity

    def get_state(self) -> BackpressureState:
        with self._lock:
            return self._adapter.state()

    def acquire(self) -> kernel.PermitToken:
        """Block until a permit is available and return its token. Raises
        BackpressureQueueFull if the waiter queue is at capacity."""
        a = self._adapter
        with self._lock:
            backoff = a.backoff_s if a.gated else 0.0
        if backoff > 0:
            # Backoff-at-floor: sleep outside the lock to rate-limit at floor.
            self._clock.sleep_sync(backoff)
        with self._lock:
            token = a.try_acquire()
            if token is not None:
                return token
            if a.waiters >= _MAX_WAITERS:
                raise _queue_full()
            a.waiters += 1
            try:
                while token is None:
                    self._condition.wait()
                    token = a.try_acquire()
                return token
            finally:
                a.waiters -= 1

    def release(self, token: kernel.PermitToken | None = None) -> None:
        """Release the permit ``token`` names and wake one waiter if queued."""
        with self._lock:
            self._adapter.release(token)
            self._condition.notify()

    def record_backpressure(self) -> None:
        """Record a backpressure signal from the server."""
        with self._lock:
            # Read the clock under the lock so concurrent calls apply timestamps in order.
            now_ms = _now_ms(self._clock)
            self._adapter.on_backpressure(now_ms)

    def record_healthy_hint(self) -> None:
        """Record a successful (non-backpressure) completion. Triggers passive recovery."""
        with self._lock:
            # Read the clock under the lock so concurrent calls apply timestamps in order.
            now_ms = _now_ms(self._clock)
            if self._adapter.on_healthy(now_ms):
                self._condition.notify_all()


class AsyncBackpressureManager:
    """Asyncio-based adaptive backpressure manager for the async CamundaAsyncClient.

    Same kernel-backed gate as :class:`BackpressureManager`, with an ``asyncio.Condition``.
    """

    def __init__(
        self,
        *,
        profile: BackpressureProfile = "BALANCED",
        logger: SdkLogger | None = None,
        clock: Clock | None = None,
    ) -> None:
        self._clock: Clock = clock if clock is not None else live_clock
        self._lock = asyncio.Lock()
        self._condition = asyncio.Condition(self._lock)
        self._observe_only = profile == "LEGACY"
        self._adapter = _GateAdapter(self._observe_only, logger)

    @property
    def _waiters(self) -> int:
        return self._adapter.waiters

    @_waiters.setter
    def _waiters(self, value: int) -> None:
        self._adapter.waiters = value

    @property
    def severity(self) -> BackpressureSeverity:
        return self._adapter.gate.severity

    def get_state(self) -> BackpressureState:
        # Lock-free read of approximate state (acceptable for observability).
        return self._adapter.state()

    async def acquire(self) -> kernel.PermitToken:
        """Await until a permit is available and return its token."""
        a = self._adapter
        backoff = a.backoff_s if a.gated else 0.0
        if backoff > 0:
            await self._clock.sleep(backoff)
        async with self._condition:
            token = a.try_acquire()
            if token is not None:
                return token
            if a.waiters >= _MAX_WAITERS:
                raise _queue_full()
            a.waiters += 1
            try:
                while token is None:
                    await self._condition.wait()
                    token = a.try_acquire()
                return token
            finally:
                a.waiters -= 1

    async def release(self, token: kernel.PermitToken | None = None) -> None:
        async with self._condition:
            self._adapter.release(token)
            self._condition.notify()

    async def record_backpressure(self) -> None:
        async with self._lock:
            now_ms = _now_ms(self._clock)
            self._adapter.on_backpressure(now_ms)

    async def record_healthy_hint(self) -> None:
        async with self._condition:
            now_ms = _now_ms(self._clock)
            if self._adapter.on_healthy(now_ms):
                self._condition.notify_all()


_BP_RECORDED_ATTR = "_camunda_bp_recorded"


def mark_backpressure_recorded(exc: BaseException) -> None:
    """Mark an exception whose backpressure signal was already recorded on the gate.

    The per-attempt wrapper records a 429 *before* releasing its permit, so a queued
    caller never wakes under the old concurrency cap; the retry callback and the outer
    handler then skip it instead of counting the same response twice.
    """
    with contextlib.suppress(Exception):  # exceptions with __slots__
        setattr(exc, _BP_RECORDED_ATTR, True)


def backpressure_recorded(exc: BaseException) -> bool:
    """True if ``mark_backpressure_recorded`` was called on ``exc``."""
    return bool(getattr(exc, _BP_RECORDED_ATTR, False))
