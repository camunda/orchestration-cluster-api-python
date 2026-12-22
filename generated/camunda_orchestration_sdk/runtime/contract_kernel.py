"""Camunda contract kernel: the pure state machines every SDK worker shares.

This module is a line-by-line port of ``Camunda_Contract`` from
https://github.com/camunda/orchestration-cluster-api-ada (``src/camunda_contract.ads`` is the
specification, ``spec/traces/*.json`` are its golden traces). Issue #517.

Every function is pure: it takes a state (an immutable dataclass) and the event's arguments,
and returns the output together with the next state. Nothing here sleeps, locks, reads a
clock or draws a random number. Time is an argument (``now_ms``); waiter queues, sleeps,
mutexes and jitter stay in the adapters (``job_worker.py``, ``backpressure.py``).

Invariants the traces do not check, which the adapters must preserve:

1. Complete, fail and throw settle a job only while its lease is held.
2. Only ``activate`` is admitted against the worker AIMD limit; settling RPCs are not gated.
3. Worker slots (:class:`SlotState`) and the HTTP permit gate (:class:`HttpGateState`) do not
   share a counter. Completing, failing or throwing a job does not go through the HTTP gate.
4. The worker mutates kernel state only through these functions.

Do not add a second copy of this arithmetic elsewhere in the SDK: call the kernel.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

__all__ = [
    "ATTEMPT_COUNT_LAST",
    "DEFAULT_FLOOR_BACKOFF_BASE_MS",
    "DEFAULT_FLOOR_BACKOFF_CAP_MS",
    "DEFAULT_INITIATION_CAP",
    "DEFAULT_LINK_BASE_MS",
    "DEFAULT_LINK_CAP_MS",
    "DEFAULT_LINK_MAX_FAILURES",
    "DEFAULT_LINK_MIN_UP_MS",
    "DEFAULT_LINK_REPROBE_MS",
    "ERROR_STREAK_LAST",
    "GATE_GENERATION_LAST",
    "GATE_MS_LAST",
    "LOW_RATIO_PERCENT",
    "MIN_RATIO_SAMPLES",
    "RECONNECT_COUNT_LAST",
    "SLOT_COUNT_LAST",
    "WINDOW_COUNT_LAST",
    "WINDOW_IDLE_RESET_MS",
    "ActivateErrorClass",
    "AuthBackoffState",
    "AuthEvent",
    "AuthOutput",
    "BackpressureState",
    "CallClass",
    "CallTiming",
    "CommandSettle",
    "FalconFrame",
    "FalconLinkState",
    "FloorBackoff",
    "FrameRoute",
    "GateSeverity",
    "GateSnapshot",
    "GiveUpReason",
    "HandlerCommand",
    "HandlerDecision",
    "HandlerOutcome",
    "HandlerReason",
    "HttpGateState",
    "InitiationAdmission",
    "InitiationLimiterState",
    "InitiationOverflow",
    "LeaseStatus",
    "LinkAction",
    "LinkEvent",
    "LinkOutput",
    "LinkPhase",
    "PermitToken",
    "PollEvent",
    "PollOutput",
    "PollPacing",
    "PollState",
    "PoolCallKind",
    "RetryAction",
    "RetryCommand",
    "RetryDecision",
    "RpcKind",
    "SettleEvent",
    "SettleKind",
    "SettleOutput",
    "SettlePhase",
    "SettleTransport",
    "SettlementKind",
    "SignalClass",
    "SignalRoute",
    "SlotState",
    "TransportPoolState",
    "acquire_permit",
    "activation_floor",
    "admits_rpc",
    "auth_step",
    "auth_window_open",
    "can_acquire",
    "classify_activate_error",
    "closed_orphans",
    "counts_as_completed",
    "decide_handler",
    "elapsed_ms",
    "expire_lease",
    "free_slots",
    "gate_at_floor",
    "gate_floor_backoff",
    "gate_is_unlimited",
    "gate_permits_max",
    "gate_snapshot",
    "idle_streams",
    "initiation_acquire",
    "initiation_release",
    "initiation_step",
    "is_backpressure_status",
    "is_drained",
    "is_job_command_outcome_unknown",
    "is_job_command_retryable",
    "is_not_applied_status",
    "is_outcome_unknown_status",
    "is_retryable_status",
    "jitter_min",
    "link_step",
    "live_in_flight",
    "make_auth_backoff",
    "make_backpressure",
    "make_bounded_transport_pool",
    "make_command_settle",
    "make_falcon_link",
    "make_http_gate",
    "make_initiation_limiter",
    "make_poll",
    "make_slot_state",
    "make_transport_pool",
    "map_frame",
    "mark_stopped",
    "may_release_slot",
    "may_retry",
    "may_send",
    "may_settle",
    "next_link_backoff",
    "on_backpressure",
    "on_healthy",
    "on_http_backpressure",
    "on_http_healthy",
    "poll_step",
    "pool_acquire",
    "pool_connection_closed",
    "pool_rejection_step",
    "pool_release",
    "pool_size_for",
    "release_permit",
    "release_slots",
    "requested_batch_size",
    "reserve_slots",
    "rest_resend_safe",
    "retry_delay_ms",
    "retry_step",
    "route_of",
    "route_outcome",
    "settle_lease",
    "settle_on_link_loss",
    "settle_step",
    "should_repoll",
    "split_timing",
    "uses_backpressure_gate",
    "uses_falcon",
    "wire_capacity",
]

# Ada subtype bounds (Camunda_Contract).
SLOT_COUNT_LAST = 10_000  # Slot_Count'Last / Positive_Slots'Last
GATE_MS_LAST = 1_000_000_000  # Gate_Ms'Last
GATE_GENERATION_LAST = 1_000_000_000  # Gate_Generation'Last
ATTEMPT_COUNT_LAST = 100  # Attempt_Count'Last


# --------------------------------------------------------------------------------------
# Worker in-flight slots (traces/slots.json)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class SlotState:
    """Activation slots held by one worker against ``capacity`` (= ``maxJobs``)."""

    capacity: int = 32
    in_flight: int = 0
    stopped: bool = False


def make_slot_state(capacity: int) -> SlotState:
    return SlotState(capacity=capacity, in_flight=0, stopped=False)


def free_slots(s: SlotState) -> int:
    return s.capacity - s.in_flight


def requested_batch_size(s: SlotState, permitted: int) -> int:
    """``min(capacity - inFlight, permitted)``, or 0 once stopped."""
    free = s.capacity - s.in_flight
    if s.stopped:
        return 0
    if free <= permitted:
        return free
    return permitted


def reserve_slots(s: SlotState, count: int) -> tuple[int, SlotState]:
    """Reserve up to ``count`` slots; returns ``(taken, next_state)``."""
    free = s.capacity - s.in_flight
    if s.stopped:
        return 0, s
    if count <= free:
        return count, replace(s, in_flight=s.in_flight + count)
    return free, replace(s, in_flight=s.capacity)


def release_slots(s: SlotState, count: int) -> tuple[bool, SlotState]:
    """Release ``count`` slots (clamped at 0); returns ``(wake_poller, next_state)``."""
    was_full = s.in_flight == s.capacity
    in_flight = 0 if count >= s.in_flight else s.in_flight - count
    nxt = replace(s, in_flight=in_flight)
    wake = (not nxt.stopped) and was_full and nxt.in_flight < nxt.capacity
    return wake, nxt


def mark_stopped(s: SlotState) -> SlotState:
    return replace(s, stopped=True)


def is_drained(s: SlotState) -> bool:
    return s.stopped and s.in_flight == 0


# --------------------------------------------------------------------------------------
# Worker-poller AIMD backpressure (traces/backpressure.json, traces/rpc_gate.json)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class BackpressureState:
    min_limit: int = 8
    max_limit: int = 32
    current_limit: int = 32
    healthy_streak: int = 0
    recovery_window: int = 16
    observe_only: bool = False


def activation_floor(capacity: int) -> int:
    return 1 if capacity // 4 < 1 else capacity // 4


def make_backpressure(
    min_limit: int = 8,
    max_limit: int = 32,
    recovery_window: int = 16,
    observe_only: bool = False,
) -> BackpressureState:
    return BackpressureState(
        min_limit=min_limit,
        max_limit=max_limit,
        current_limit=max_limit,
        healthy_streak=0,
        recovery_window=recovery_window,
        observe_only=observe_only,
    )


def on_backpressure(b: BackpressureState) -> BackpressureState:
    reduced = min(b.current_limit - 1, (b.current_limit * 9 + 5) // 10)
    if b.observe_only:
        return b
    if reduced < b.min_limit:
        return replace(b, current_limit=b.min_limit)
    return replace(b, current_limit=reduced)


def on_healthy(b: BackpressureState) -> BackpressureState:
    step = (b.max_limit + 3) // 4
    if b.healthy_streak + 1 >= b.recovery_window:
        limit = (
            b.max_limit
            if b.current_limit + step >= b.max_limit
            else b.current_limit + step
        )
        return replace(b, healthy_streak=0, current_limit=limit)
    return replace(b, healthy_streak=b.healthy_streak + 1)


RpcKind = Literal["activate", "complete", "fail", "throw"]


def uses_backpressure_gate(rpc: RpcKind) -> bool:
    return rpc == "activate"


def admits_rpc(b: BackpressureState, rpc: RpcKind, outstanding: int) -> bool:
    if rpc == "activate":
        return outstanding < b.current_limit
    return True


# --------------------------------------------------------------------------------------
# Retry / backoff and the per-call Step loop (traces/retry.json)
# --------------------------------------------------------------------------------------


def is_retryable_status(status: int) -> bool:
    return status in (0, 429, 502, 503, 504)


def is_backpressure_status(status: int) -> bool:
    return status in (429, 503)


def is_not_applied_status(status: int) -> bool:
    """The server rejected the call before applying it (429 / 503): a resend is always safe."""
    return status in (429, 503)


def is_outcome_unknown_status(status: int) -> bool:
    """The call may have been applied (500, 502, 504 and every other 5xx except 503)."""
    return status >= 500 and status != 503


def is_job_command_retryable(status: int, request_sent: bool) -> bool:
    return status == 429 or status == 503 or (status == 0 and not request_sent)


def is_job_command_outcome_unknown(status: int, request_sent: bool) -> bool:
    return (status == 0 and request_sent) or (status >= 500 and status != 503)


def retry_delay_ms(attempt: int, base_ms: int, max_delay_ms: int) -> int:
    """Exponential backoff before jitter: ``base_ms * 2**(attempt-1)`` capped at the max."""
    delay = base_ms
    for _ in range(2, attempt + 1):
        if delay > max_delay_ms // 2:
            return max_delay_ms
        delay = delay * 2
    return delay


CallClass = Literal["ordinary", "jobCommand"]
RetryCommand = Literal["complete", "fail", "throw"]
RetryAction = Literal["done", "retry", "giveUp"]
GiveUpReason = Literal["none", "exhausted", "outcomeUnknown", "notFound", "terminal"]


@dataclass(frozen=True)
class RetryDecision:
    action: RetryAction = "done"
    reason: GiveUpReason = "none"
    delay_ms: int = 0
    next_attempt: int = 1


def retry_step(
    call_class: CallClass,
    attempt: int,
    status: int,
    request_sent: bool,
    max_attempts: int,
    base_ms: int,
    max_delay_ms: int,
    command: RetryCommand = "complete",
    fenced: bool = False,
    saw_unknown: bool = False,
    within_cutoff: bool = False,
    idempotent: bool = True,
    retry_unknown_outcome: bool = False,
) -> RetryDecision:
    """One retry decision for an ordinary call or a job command (Ada ``Step``).

    An ordinary call that is not ``idempotent`` (create, deploy, broadcast, publish without id)
    resends a not-applied status (429, 503, pre-send transport error) within the budget, but an
    unknown outcome (500, 502, 504, other 5xx except 503, post-send transport error) only when
    the caller opted in with ``retry_unknown_outcome``; otherwise it gives up with
    ``outcomeUnknown``. ``saw_unknown`` is the flag from earlier attempts.
    """

    def retry_now() -> RetryDecision:
        return RetryDecision(
            action="retry",
            reason="none",
            delay_ms=retry_delay_ms(attempt, base_ms, max_delay_ms),
            next_attempt=attempt + 1,
        )

    def stop(why: GiveUpReason) -> RetryDecision:
        return RetryDecision(
            action="giveUp", reason=why, delay_ms=0, next_attempt=attempt
        )

    success = RetryDecision(
        action="done", reason="none", delay_ms=0, next_attempt=attempt
    )
    unknown_now = saw_unknown or is_job_command_outcome_unknown(status, request_sent)
    may_send_retry = command == "complete" or fenced or not unknown_now or within_cutoff

    if 200 <= status <= 299:
        return success
    if call_class == "jobCommand":
        if attempt > 1 and (status == 404 or (status == 409 and fenced)):
            return success
        if (
            is_job_command_retryable(status, request_sent)
            or is_job_command_outcome_unknown(status, request_sent)
        ) and may_send_retry:
            if attempt < max_attempts and attempt < ATTEMPT_COUNT_LAST:
                return retry_now()
            if unknown_now:
                return stop("outcomeUnknown")
            return stop("exhausted")
        if status == 404:
            return stop("notFound")
        if is_job_command_outcome_unknown(status, request_sent) or (
            saw_unknown and is_job_command_retryable(status, request_sent)
        ):
            return stop("outcomeUnknown")
        return stop("terminal")
    if not idempotent:
        if is_job_command_retryable(status, request_sent) or (
            retry_unknown_outcome
            and is_retryable_status(status)
            and is_job_command_outcome_unknown(status, request_sent)
        ):
            if attempt < max_attempts and attempt < ATTEMPT_COUNT_LAST:
                return retry_now()
            if unknown_now:
                return stop("outcomeUnknown")
            return stop("exhausted")
        if unknown_now:
            # A later rejection does not show the earlier unknown attempt was not applied.
            return stop("outcomeUnknown")
        return stop("terminal")
    if is_retryable_status(status):
        if attempt < max_attempts and attempt < ATTEMPT_COUNT_LAST:
            return retry_now()
        return stop("exhausted")
    return stop("terminal")


# --------------------------------------------------------------------------------------
# Job lease (traces/lease.json)
# --------------------------------------------------------------------------------------

LeaseStatus = Literal["held", "lost", "settled"]
SettleKind = Literal["complete", "fail", "throw"]


def may_settle(lease: LeaseStatus) -> bool:
    return lease == "held"


def settle_lease(lease: LeaseStatus, kind: SettleKind) -> tuple[bool, LeaseStatus]:
    """Settle the job (any ``kind``) while held; returns ``(permitted, next_lease)``."""
    del kind  # the kind does not change the lease transition
    if lease == "held":
        return True, "settled"
    return False, lease


def expire_lease(lease: LeaseStatus) -> LeaseStatus:
    return "lost" if lease == "held" else lease


# --------------------------------------------------------------------------------------
# HTTP permit gate (traces/http_gate.json)
# --------------------------------------------------------------------------------------

GateSeverity = Literal["healthy", "soft", "severe"]

# Recovery-window rules (Rust SDK #203 parity, Ada ``Min_Ratio_Samples`` and friends): while
# capped, each recovery interval judges the outcomes since the last check. A window of at least
# MIN_RATIO_SAMPLES with a backpressure ratio below LOW_RATIO_PERCENT recovers even if not quiet;
# a sampled window at or above it is sustained pressure. No outcome for WINDOW_IDLE_RESET_MS drops
# the carried window. A lone signal does not interrupt a running sustained-health clock.
MIN_RATIO_SAMPLES = 10
LOW_RATIO_PERCENT = 10
WINDOW_IDLE_RESET_MS = 10_000
WINDOW_COUNT_LAST = 1_000_000  # Window_Count'Last


@dataclass(frozen=True)
class PermitToken:
    """What :func:`acquire_permit` hands out and :func:`release_permit` consumes."""

    counted: bool = False
    generation: int = 0


@dataclass(frozen=True)
class HttpGateState:
    observe_only: bool = False
    unlimited: bool = True
    permits_max: int = 16
    in_flight: int = 0
    carried: int = 0
    floor: int = 1
    bootstrap: int = 16
    soft_num: int = 7
    soft_den: int = 10
    severe_num: int = 1
    severe_den: int = 2
    grow_num: int = 3
    grow_den: int = 2
    grow_enabled: bool = True
    severe_threshold: int = 3
    consecutive: int = 0
    severity: GateSeverity = "healthy"
    last_event_ms: int = 0
    last_recover_ms: int = 0
    healthy_since_ms: int = 0
    has_healthy_since: bool = False
    recovery_interval: int = 1_000
    recovery_step: int = 1
    decay_quiet_ms: int = 2_000
    unlimited_after_ms: int = 30_000
    unlimited_immediate: bool = False
    generation: int = 0
    window_backpressure: int = 0
    window_healthy: int = 0
    last_outcome_ms: int = 0
    has_last_outcome: bool = False


@dataclass(frozen=True)
class GateSnapshot:
    severity: GateSeverity
    permits_max: int
    in_flight: int
    consecutive: int


def elapsed_ms(now: int, since: int) -> int:
    """Milliseconds from ``since`` to ``now`` on the wrapping ``0 .. GATE_MS_LAST`` clock."""
    if now >= since:
        return now - since
    return now + (GATE_MS_LAST - since) + 1


def make_http_gate(
    observe_only: bool = False,
    bootstrap: int = 16,
    floor: int = 1,
    soft_num: int = 7,
    soft_den: int = 10,
    severe_num: int = 1,
    severe_den: int = 2,
    grow_num: int = 3,
    grow_den: int = 2,
    severe_threshold: int = 3,
    recovery_interval: int = 1_000,
    recovery_step: int = 1,
    decay_quiet_ms: int = 2_000,
    unlimited_after_ms: int = 30_000,
    grow_enabled: bool = True,
    unlimited_immediate: bool = False,
) -> HttpGateState:
    return HttpGateState(
        observe_only=observe_only,
        unlimited=True,
        permits_max=bootstrap,
        in_flight=0,
        carried=0,
        floor=floor,
        bootstrap=bootstrap,
        soft_num=soft_num,
        soft_den=soft_den,
        severe_num=severe_num,
        severe_den=severe_den,
        grow_num=grow_num,
        grow_den=grow_den,
        grow_enabled=grow_enabled,
        severe_threshold=severe_threshold,
        recovery_interval=recovery_interval,
        recovery_step=recovery_step,
        decay_quiet_ms=decay_quiet_ms,
        unlimited_after_ms=unlimited_after_ms,
        unlimited_immediate=unlimited_immediate,
        generation=0,
    )


def _scale_down(permits: int, num: int, den: int) -> int:
    raw = (permits * num + den - 1) // den
    if raw < 1:
        return 1
    if raw > permits:
        return permits
    return raw


def _scale_up(permits: int, num: int, den: int) -> int:
    raw = (permits * num + den - 1) // den
    if raw > SLOT_COUNT_LAST:
        return SLOT_COUNT_LAST
    if raw < permits:
        return permits
    return raw


def can_acquire(g: HttpGateState) -> bool:
    if g.observe_only or g.unlimited:
        return g.in_flight + g.carried < SLOT_COUNT_LAST
    return g.in_flight + g.carried < g.permits_max


def acquire_permit(g: HttpGateState) -> tuple[bool, PermitToken, HttpGateState]:
    """Try to take a permit; returns ``(acquired, token, next_state)``."""
    if g.observe_only or g.unlimited:
        if g.in_flight + g.carried < SLOT_COUNT_LAST:
            return (
                True,
                PermitToken(True, g.generation),
                replace(g, carried=g.carried + 1),
            )
        return False, PermitToken(False, g.generation), g
    if g.in_flight + g.carried < g.permits_max:
        return (
            True,
            PermitToken(True, g.generation),
            replace(g, in_flight=g.in_flight + 1),
        )
    return False, PermitToken(False, g.generation), g


def release_permit(
    g: HttpGateState, token: PermitToken
) -> tuple[PermitToken, HttpGateState]:
    """Consume ``token``; returns ``(spent_token, next_state)``. A spent token is a no-op."""
    spent = PermitToken(False, token.generation)
    if not token.counted:
        return spent, g
    if g.unlimited or token.generation != g.generation:
        if g.carried > 0:
            return spent, replace(g, carried=g.carried - 1)
        return spent, g
    if g.in_flight > 0:
        return spent, replace(g, in_flight=g.in_flight - 1)
    if g.carried > 0:
        return spent, replace(g, carried=g.carried - 1)
    return spent, g


def _count_outcome(g: HttpGateState, is_bp: bool) -> HttpGateState:
    """Count one outcome in the window, halving both counters first when either is full."""
    bp, healthy = g.window_backpressure, g.window_healthy
    if bp == WINDOW_COUNT_LAST or healthy == WINDOW_COUNT_LAST:
        bp, healthy = bp // 2, healthy // 2
    if is_bp:
        bp += 1
    else:
        healthy += 1
    return replace(g, window_backpressure=bp, window_healthy=healthy)


def _clear_healthy_since(g: HttpGateState) -> HttpGateState:
    return replace(g, has_healthy_since=False, healthy_since_ms=0)


def _judge_window(g: HttpGateState) -> tuple[bool, bool, HttpGateState]:
    """Judge the window ending at this check; returns ``(sampled, low, next_state)``."""
    bp = g.window_backpressure
    total = bp + g.window_healthy
    sampled = total >= MIN_RATIO_SAMPLES
    if sampled:
        g = replace(g, window_backpressure=0, window_healthy=0)
    low = sampled and bp * 100 < total * LOW_RATIO_PERCENT
    return sampled, low, g


def _begin_outcome(g: HttpGateState, now_ms: int) -> HttpGateState:
    """Stamp an outcome; drop a carried window after an idle gap."""
    if (
        g.has_last_outcome
        and elapsed_ms(now_ms, g.last_outcome_ms) > WINDOW_IDLE_RESET_MS
    ):
        if g.window_backpressure > 0:
            g = _clear_healthy_since(g)
        g = replace(g, window_backpressure=0, window_healthy=0)
    return replace(g, last_outcome_ms=now_ms, has_last_outcome=True)


def _judge_unlimited_window(g: HttpGateState, now_ms: int) -> HttpGateState:
    """While Unlimited with a sustained-health clock, a sampled non-low window clears it."""
    if g.observe_only or not g.unlimited or not g.has_healthy_since:
        return g
    if elapsed_ms(now_ms, g.last_recover_ms) < g.recovery_interval:
        return g
    g = replace(g, last_recover_ms=now_ms)
    sampled, low, g = _judge_window(g)
    if sampled and not low:
        g = _clear_healthy_since(g)
    return g


def on_http_backpressure(g: HttpGateState, now_ms: int) -> HttpGateState:
    """A 429 / RESOURCE_EXHAUSTED at ``now_ms`` (Ada ``On_Http_Backpressure``)."""
    # A signal after a long silence while Unlimited is a fresh episode: expire the clock.
    if (
        g.unlimited
        and g.has_healthy_since
        and elapsed_ms(now_ms, g.last_event_ms) >= g.unlimited_after_ms
    ):
        g = _clear_healthy_since(g)
    g = _begin_outcome(g, now_ms)
    g = replace(g, last_event_ms=now_ms, consecutive=g.consecutive + 1)
    g = _count_outcome(g, True)
    g = _judge_unlimited_window(g, now_ms)
    if g.consecutive > 1 or g.consecutive >= g.severe_threshold:
        g = _clear_healthy_since(g)
    if not g.observe_only and g.unlimited and not g.has_healthy_since:
        g = replace(
            g,
            permits_max=g.bootstrap,
            unlimited=False,
            generation=g.generation + 1,
            window_backpressure=0,
            window_healthy=0,
        )
    if g.consecutive >= g.severe_threshold:
        g = replace(g, severity="severe")
        if g.observe_only or g.unlimited:
            return g
        nxt = _scale_down(g.permits_max, g.severe_num, g.severe_den)
    else:
        # A trickle signal while the sustained-health clock runs is judged by the window.
        if g.severity == "healthy" and not g.has_healthy_since:
            g = replace(g, severity="soft")
        if (
            g.observe_only
            or g.unlimited
            or g.severity == "healthy"
            or g.has_healthy_since
        ):
            return g
        nxt = _scale_down(g.permits_max, g.soft_num, g.soft_den)
    if nxt < g.floor:
        nxt = g.floor
    if nxt < g.permits_max:
        kept = min(g.in_flight, nxt)
        surplus = g.in_flight - kept
        g = replace(g, in_flight=kept, carried=g.carried + surplus, permits_max=nxt)
    return g


def _grow_low(g: HttpGateState) -> int:
    """A low-ratio window grows by at least ``recovery_step`` (or the multiplier, if larger)."""
    if g.permits_max <= SLOT_COUNT_LAST - g.recovery_step:
        grown = g.permits_max + g.recovery_step
    else:
        grown = SLOT_COUNT_LAST
    if g.grow_enabled:
        grown = max(grown, _scale_up(g.permits_max, g.grow_num, g.grow_den))
    return grown


def _maybe_recover(g: HttpGateState, now_ms: int) -> HttpGateState:
    if g.observe_only or g.unlimited:
        return g
    if elapsed_ms(now_ms, g.last_recover_ms) < g.recovery_interval:
        return g
    g = replace(g, last_recover_ms=now_ms)
    sampled, low, g = _judge_window(g)
    worsening = sampled and not low
    if worsening:
        g = _clear_healthy_since(g)
        if g.severity == "healthy":
            g = replace(g, severity="soft")
    quiet = (
        elapsed_ms(now_ms, g.last_event_ms) > g.decay_quiet_ms
        and g.window_backpressure == 0
    )
    if (quiet or low) and not worsening:
        if g.severity == "severe":
            g = replace(g, severity="soft")
        elif g.severity == "soft":
            g = replace(g, severity="healthy")
        if g.severity == "healthy":
            g = replace(g, consecutive=0)
            if not g.has_healthy_since:
                g = replace(g, has_healthy_since=True, healthy_since_ms=now_ms)
    if g.severity == "healthy":
        if g.window_backpressure > 0:
            return g
        if (
            g.has_healthy_since
            and g.generation <= GATE_GENERATION_LAST - 2
            and (
                g.unlimited_immediate
                or elapsed_ms(now_ms, g.healthy_since_ms) >= g.unlimited_after_ms
            )
        ):
            return replace(
                g,
                in_flight=0,
                carried=g.carried + g.in_flight,
                generation=g.generation + 1,
                unlimited=True,
                window_backpressure=0,
                window_healthy=0,
            )
        if low:
            return replace(g, permits_max=_grow_low(g))
        if g.grow_enabled:
            return replace(
                g, permits_max=_scale_up(g.permits_max, g.grow_num, g.grow_den)
            )
        return g
    if low:
        return replace(g, permits_max=_grow_low(g))
    if g.permits_max < g.bootstrap:
        if g.permits_max <= SLOT_COUNT_LAST - g.recovery_step:
            grown = g.permits_max + g.recovery_step
        else:
            grown = SLOT_COUNT_LAST
        g = replace(g, permits_max=min(grown, g.bootstrap))
    return g


def on_http_healthy(g: HttpGateState, now_ms: int) -> HttpGateState:
    """A successful gated RPC at ``now_ms``; piggy-backs time-based recovery."""
    g = _begin_outcome(g, now_ms)
    g = replace(g, consecutive=0)
    if not g.unlimited or g.has_healthy_since:
        g = _count_outcome(g, False)
    g = _judge_unlimited_window(g, now_ms)
    return _maybe_recover(g, now_ms)


def gate_is_unlimited(g: HttpGateState) -> bool:
    return g.unlimited


def gate_permits_max(g: HttpGateState) -> int:
    return 0 if g.unlimited else g.permits_max


def gate_snapshot(g: HttpGateState) -> GateSnapshot:
    return GateSnapshot(
        severity=g.severity,
        permits_max=gate_permits_max(g),
        in_flight=g.in_flight + g.carried,
        consecutive=g.consecutive,
    )


# --------------------------------------------------------------------------------------
# Handler settlement (traces/handler.json)
# --------------------------------------------------------------------------------------

HandlerOutcome = Literal["returned", "raised", "commandError"]
SettlementKind = Literal["complete", "leave", "fail", "throw"]
HandlerCommand = Literal["none", "complete", "fail", "throw"]
HandlerReason = Literal["apply", "leave", "skipLedger", "commandError"]


@dataclass(frozen=True)
class HandlerDecision:
    command: HandlerCommand = "none"
    retries: int = 0
    reason: HandlerReason = "apply"
    suppressed: HandlerCommand = "none"


def _fail_retries(asked: int, job_retries: int) -> int:
    if asked >= 0:
        return asked
    if job_retries > 0:
        return job_retries - 1
    return 0


def decide_handler(
    outcome: HandlerOutcome,
    kind: SettlementKind = "complete",
    ledger_terminal: bool = False,
    job_retries: int = 1,
    asked_retries: int = -1,
) -> HandlerDecision:
    skip = ledger_terminal and not (outcome == "returned" and kind == "leave")
    if skip:
        suppressed: HandlerCommand
        if outcome != "returned":
            suppressed = "fail"
        elif kind == "complete":
            suppressed = "complete"
        elif kind == "throw":
            suppressed = "throw"
        else:
            suppressed = "fail"
        return HandlerDecision("none", 0, "skipLedger", suppressed)
    if outcome == "commandError":
        return HandlerDecision("none", 0, "commandError", "none")
    if outcome == "raised":
        return HandlerDecision("fail", _fail_retries(-1, job_retries), "apply", "none")
    if kind == "complete":
        return HandlerDecision("complete", 0, "apply", "none")
    if kind == "leave":
        return HandlerDecision("none", 0, "leave", "none")
    if kind == "throw":
        return HandlerDecision("throw", 0, "apply", "none")
    return HandlerDecision(
        "fail", _fail_retries(asked_retries, job_retries), "apply", "none"
    )


# --------------------------------------------------------------------------------------
# Job command settlement, REST and Falcon (traces/settle.json)
# --------------------------------------------------------------------------------------

SettlePhase = Literal["pending", "sent", "confirmed", "rejected", "unknown"]
SettleTransport = Literal["rest", "falcon"]
SettleEvent = Literal[
    "send",
    "ackOk",
    "ackRejected",
    "ackNotApplied",
    "errorBeforeSend",
    "errorAfterSend",
    "duplicateAck",
    "ackForUnknownCommand",
    "fallbackToRest",
    "abandon",
    "tick",
]
_FINAL_PHASES: frozenset[str] = frozenset({"confirmed", "rejected", "unknown"})


@dataclass(frozen=True)
class CommandSettle:
    phase: SettlePhase = "pending"
    transport: SettleTransport = "rest"
    attempted: bool = False
    released: bool = False
    completed: bool = False
    ack_timeout_ms: int = 30_000


@dataclass(frozen=True)
class SettleOutput:
    release_slot: bool = False
    count_completed: bool = False
    ignored: bool = False


def make_command_settle(
    transport: SettleTransport, ack_timeout_ms: int = 30_000
) -> CommandSettle:
    return CommandSettle(
        phase="pending", transport=transport, ack_timeout_ms=ack_timeout_ms
    )


def counts_as_completed(c: CommandSettle) -> bool:
    return c.phase == "confirmed"


def may_release_slot(c: CommandSettle) -> bool:
    return c.phase in _FINAL_PHASES


def may_send(c: CommandSettle) -> bool:
    return c.phase == "pending"


def may_retry(c: CommandSettle) -> bool:
    return c.phase == "pending" and c.attempted


def settle_step(
    c: CommandSettle, event: SettleEvent, elapsed: int = 0
) -> tuple[SettleOutput, CommandSettle]:
    """Advance one job command's settlement; returns ``(output, next_state)``."""
    ignored = SettleOutput(release_slot=False, count_completed=False, ignored=True)
    applied = SettleOutput(release_slot=False, count_completed=False, ignored=False)

    def finish(phase: SettlePhase) -> tuple[SettleOutput, CommandSettle]:
        done = phase == "confirmed"
        return (
            SettleOutput(release_slot=True, count_completed=done, ignored=False),
            replace(c, phase=phase, released=True, completed=done),
        )

    if c.phase in _FINAL_PHASES:
        return ignored, c
    if event == "send":
        if c.phase == "pending":
            return applied, replace(c, phase="sent")
    elif event == "ackOk":
        if c.phase == "sent":
            return finish("confirmed")
    elif event == "ackRejected":
        if c.phase == "sent":
            return finish("rejected")
    elif event == "ackNotApplied":
        if c.phase == "sent":
            return applied, replace(c, phase="pending", attempted=True)
    elif event == "errorBeforeSend":
        if c.phase == "pending":
            return applied, replace(c, attempted=True)
    elif event == "errorAfterSend":
        if c.phase == "sent":
            return finish("unknown")
    elif event == "fallbackToRest":
        if c.phase == "sent":
            return finish("unknown")
        if c.transport == "falcon":
            return applied, replace(c, transport="rest")
    elif event == "abandon":
        if c.phase == "pending":
            return finish("rejected")
    elif event == "tick":
        if c.phase == "sent" and elapsed >= c.ack_timeout_ms:
            return finish("unknown")
    return ignored, c


# --------------------------------------------------------------------------------------
# Poll machine (traces/poll.json)
# --------------------------------------------------------------------------------------

ActivateErrorClass = Literal["transient", "auth"]
PollEvent = Literal["activateOk", "activateError", "tick"]
PollPacing = Literal["immediate", "empty", "error", "authHold"]
ERROR_STREAK_LAST = 100  # Error_Streak'Last


@dataclass(frozen=True)
class PollState:
    error_base_ms: int = 2_000
    error_cap_ms: int = 60_000
    poll_interval_ms: int = 0
    streak: int = 0
    backoff_ms: int = 0
    pacing: PollPacing = "immediate"
    wait_min_ms: int = 0
    wait_max_ms: int = 0


@dataclass(frozen=True)
class PollOutput:
    min_ms: int = 0
    max_ms: int = 0
    pacing: PollPacing = "immediate"
    ready: bool = True


def classify_activate_error(status: int) -> ActivateErrorClass:
    return "auth" if status in (401, 403) else "transient"


def make_poll(
    poll_interval_ms: int = 0, error_base_ms: int = 2_000, error_cap_ms: int = 60_000
) -> PollState:
    return PollState(
        error_base_ms=error_base_ms,
        error_cap_ms=error_cap_ms,
        poll_interval_ms=poll_interval_ms,
    )


def jitter_min(d: int) -> int:
    """Lower bound of the jitter range for a delay ``d``: ``d - d // 2``."""
    return d - d // 2


def should_repoll(s: SlotState) -> bool:
    return (not s.stopped) and free_slots(s) >= activation_floor(s.capacity)


def poll_step(
    p: PollState,
    event: PollEvent,
    n_jobs: int = 0,
    error_class: ActivateErrorClass = "transient",
    elapsed: int = 0,
) -> tuple[PollOutput, PollState]:
    """Pace the next activation poll; returns ``(output, next_state)``."""
    floor = p.poll_interval_ms
    if event == "tick":
        return (
            PollOutput(
                p.wait_min_ms, p.wait_max_ms, p.pacing, elapsed >= p.wait_min_ms
            ),
            p,
        )
    if event == "activateOk":
        if n_jobs == 0:
            p = replace(
                p,
                streak=0,
                backoff_ms=0,
                pacing="empty",
                wait_min_ms=floor,
                wait_max_ms=floor,
            )
        else:
            # The poll interval paces empty polls only, never a full batch.
            p = replace(
                p,
                streak=0,
                backoff_ms=0,
                pacing="immediate",
                wait_min_ms=0,
                wait_max_ms=0,
            )
    elif error_class == "auth":
        p = replace(p, pacing="authHold", wait_min_ms=floor, wait_max_ms=floor)
    else:
        if p.streak == 0:
            nxt = p.error_base_ms
        elif p.backoff_ms > p.error_cap_ms // 2:
            nxt = p.error_cap_ms
        else:
            nxt = 2 * p.backoff_ms
        p = replace(
            p,
            streak=p.streak + 1 if p.streak < ERROR_STREAK_LAST else p.streak,
            backoff_ms=nxt,
            pacing="error",
            wait_min_ms=max(jitter_min(nxt), floor),
            wait_max_ms=max(nxt, floor),
        )
    return PollOutput(p.wait_min_ms, p.wait_max_ms, p.pacing, p.wait_min_ms == 0), p


# --------------------------------------------------------------------------------------
# Client-scoped auth backoff (traces/auth.json)
# --------------------------------------------------------------------------------------

AuthEvent = Literal["rejected", "requestOk", "transientError", "probe", "tick"]


@dataclass(frozen=True)
class AuthBackoffState:
    base_ms: int = 2_000
    cap_ms: int = 60_000
    reminder_ms: int = 0
    is_rejected: bool = False
    streak: int = 0
    window_ms: int = 0
    window_start_ms: int = 0
    probe_taken: bool = False
    last_log_ms: int = 0


@dataclass(frozen=True)
class AuthOutput:
    probe_allowed: bool = True
    log_rejected: bool = False
    log_recovered: bool = False
    log_reminder: bool = False
    wait_ms: int = 0


def make_auth_backoff(
    base_ms: int = 2_000, cap_ms: int = 60_000, reminder_ms: int = 0
) -> AuthBackoffState:
    return AuthBackoffState(base_ms=base_ms, cap_ms=cap_ms, reminder_ms=reminder_ms)


def auth_window_open(a: AuthBackoffState, now_ms: int) -> bool:
    return (
        not a.is_rejected
        or not a.probe_taken
        or elapsed_ms(now_ms, a.window_start_ms) >= a.window_ms
    )


def auth_step(
    a: AuthBackoffState, event: AuthEvent, now_ms: int
) -> tuple[AuthOutput, AuthBackoffState]:
    """Advance the shared 401/403 backoff; returns ``(output, next_state)``."""
    was = a.is_rejected
    probe_allowed = True
    log_reminder = False
    if event == "rejected":
        if not a.is_rejected:
            a = replace(
                a,
                is_rejected=True,
                streak=1,
                window_ms=a.base_ms,
                window_start_ms=now_ms,
                probe_taken=True,
                last_log_ms=now_ms,
            )
        else:
            window = a.cap_ms if a.window_ms > a.cap_ms // 2 else 2 * a.window_ms
            a = replace(
                a,
                window_ms=window,
                streak=a.streak + 1 if a.streak < ERROR_STREAK_LAST else a.streak,
                window_start_ms=now_ms,
                probe_taken=True,
            )
    elif event == "requestOk":
        a = AuthBackoffState(
            base_ms=a.base_ms,
            cap_ms=a.cap_ms,
            reminder_ms=a.reminder_ms,
            last_log_ms=now_ms if was else a.last_log_ms,
        )
    elif event == "probe":
        if a.is_rejected:
            if (
                not a.probe_taken
                or elapsed_ms(now_ms, a.window_start_ms) >= a.window_ms
            ):
                a = replace(a, window_start_ms=now_ms, probe_taken=True)
            else:
                probe_allowed = False
    elif event == "tick":
        if (
            a.is_rejected
            and a.reminder_ms > 0
            and elapsed_ms(now_ms, a.last_log_ms) >= a.reminder_ms
        ):
            a = replace(a, last_log_ms=now_ms)
            log_reminder = True
    if event != "probe":
        probe_allowed = not a.is_rejected
    wait = 0
    if a.is_rejected:
        e = elapsed_ms(now_ms, a.window_start_ms)
        wait = 0 if e >= a.window_ms else a.window_ms - e
    return (
        AuthOutput(
            probe_allowed=probe_allowed,
            log_rejected=a.is_rejected and not was,
            log_recovered=was and not a.is_rejected,
            log_reminder=log_reminder,
            wait_ms=wait,
        ),
        a,
    )


# --------------------------------------------------------------------------------------
# HTTP gate floor backoff (traces/http_gate.json, event floorBackoff)
# --------------------------------------------------------------------------------------

DEFAULT_FLOOR_BACKOFF_BASE_MS = 25
DEFAULT_FLOOR_BACKOFF_CAP_MS = 2_000


@dataclass(frozen=True)
class FloorBackoff:
    min_ms: int = 0
    max_ms: int = 0


def gate_at_floor(g: HttpGateState) -> bool:
    return (not g.unlimited) and g.permits_max == g.floor


def gate_floor_backoff(
    g: HttpGateState,
    base_ms: int = DEFAULT_FLOOR_BACKOFF_BASE_MS,
    cap_ms: int = DEFAULT_FLOOR_BACKOFF_CAP_MS,
) -> FloorBackoff:
    """Jitter range to wait before acquiring at the floor while signals keep coming."""
    if gate_at_floor(g) and g.consecutive > 0:
        d = retry_delay_ms(min(g.consecutive, ATTEMPT_COUNT_LAST), base_ms, cap_ms)
        return FloorBackoff(min_ms=jitter_min(d), max_ms=d)
    return FloorBackoff()


# --------------------------------------------------------------------------------------
# Call-class routing and the initiation limiter (traces/initiation.json)
# --------------------------------------------------------------------------------------

SignalClass = Literal["activation", "initiation", "exempt"]
SignalRoute = Literal["httpGate", "caller", "none"]
InitiationOverflow = Literal["failFast", "block"]
InitiationAdmission = Literal["admitted", "wait", "rejected"]
DEFAULT_INITIATION_CAP = 256


def route_of(signal_class: SignalClass) -> SignalRoute:
    """Activation signals drive the HTTP gate; initiation signals go to the caller."""
    if signal_class == "activation":
        return "httpGate"
    if signal_class == "initiation":
        return "caller"
    return "none"


def route_outcome(
    g: HttpGateState, signal_class: SignalClass, status: int, now_ms: int
) -> HttpGateState:
    """Feed an outcome to the HTTP gate only when it is an activation signal."""
    if signal_class != "activation":
        return g
    if 200 <= status <= 299:
        return on_http_healthy(g, now_ms)
    if is_backpressure_status(status):
        return on_http_backpressure(g, now_ms)
    return g


@dataclass(frozen=True)
class InitiationLimiterState:
    enabled: bool = False
    cap: int = DEFAULT_INITIATION_CAP
    overflow: InitiationOverflow = "failFast"
    max_wait_ms: int = 0
    in_flight: int = 0


def make_initiation_limiter(
    enabled: bool = False,
    cap: int = DEFAULT_INITIATION_CAP,
    overflow: InitiationOverflow = "failFast",
    max_wait_ms: int = 0,
) -> InitiationLimiterState:
    if not enabled:
        return InitiationLimiterState()
    return InitiationLimiterState(True, cap, overflow, max_wait_ms, 0)


def initiation_acquire(
    lim: InitiationLimiterState, waited_ms: int
) -> tuple[InitiationAdmission, InitiationLimiterState]:
    """Admit, wait or reject one initiating call; returns ``(admission, next_state)``."""
    if not lim.enabled:
        return "admitted", lim
    if lim.overflow == "block" and waited_ms > 0 and waited_ms >= lim.max_wait_ms:
        # The BLOCK deadline expired while waiting: never admit late.
        return "rejected", lim
    if lim.in_flight < lim.cap:
        return "admitted", replace(lim, in_flight=lim.in_flight + 1)
    if lim.overflow == "block" and waited_ms < lim.max_wait_ms:
        return "wait", lim
    return "rejected", lim


def initiation_release(lim: InitiationLimiterState) -> InitiationLimiterState:
    if lim.in_flight > 0:
        return replace(lim, in_flight=lim.in_flight - 1)
    return lim


def initiation_step(
    attempt: int,
    status: int,
    request_sent: bool,
    max_attempts: int,
    base_ms: int,
    max_delay_ms: int,
    saw_unknown: bool = False,
    idempotent: bool = False,
    retry_unknown_outcome: bool = False,
    retry_backpressure: bool = False,
) -> RetryDecision:
    """Retry decision for an initiating call: 429/503 fail fast unless the caller opted in."""
    if is_backpressure_status(status) and not retry_backpressure:
        return RetryDecision(
            action="giveUp",
            reason="outcomeUnknown" if saw_unknown else "terminal",
            delay_ms=0,
            next_attempt=attempt,
        )
    return retry_step(
        "ordinary",
        attempt,
        status,
        request_sent,
        max_attempts,
        base_ms,
        max_delay_ms,
        saw_unknown=saw_unknown,
        idempotent=idempotent,
        retry_unknown_outcome=retry_unknown_outcome,
    )


# --------------------------------------------------------------------------------------
# Falcon adapter kernel (traces/falcon_link.json; Ada section 15)
# --------------------------------------------------------------------------------------
#
# How Falcon's own events become kernel events. Sockets, frames, clocks and random draws
# stay in an adapter; the kernel decides. This SDK has no Falcon transport yet: the kernel
# is ported so a future adapter calls it instead of a second copy of this arithmetic.

DEFAULT_LINK_BASE_MS = 250
DEFAULT_LINK_CAP_MS = 30_000
DEFAULT_LINK_MAX_FAILURES = 6
DEFAULT_LINK_REPROBE_MS = 30_000
DEFAULT_LINK_MIN_UP_MS = 5_000

FalconFrame = Literal[
    "commandResult",
    "createResult",
    "activationResponse",
    "activationError",
    "protocolError",
]
LinkPhase = Literal["probing", "up", "lost", "reconnecting", "restOnly"]
LinkEvent = Literal[
    "probeOk",
    "probeRejected",
    "probeUnsupported",
    "linkLost",
    "reconnectOk",
    "reconnectFailed",
    "tick",
]
LinkAction = Literal["none", "dial", "useFalcon", "useRest"]


@dataclass(frozen=True)
class FrameRoute:
    """Where one Falcon frame goes. ``settle`` is meaningful only when ``has_settle``."""

    signal_class: SignalClass = "exempt"
    has_settle: bool = False
    settle: SettleEvent = "tick"
    # After ``settle``, also fall back to REST (the Falcon answer counts as attempt 1).
    fallback: bool = False
    # The status to report on ``signal_class`` (route_outcome / initiation_step).
    status: int = 0
    # The frame ends the link (link_step "linkLost").
    lose_link: bool = False


def map_frame(frame: FalconFrame, status: int) -> FrameRoute:
    """Map a Falcon frame onto the existing kernels (stateless)."""
    if frame == "commandResult":
        if 200 <= status <= 299:
            return FrameRoute("exempt", True, "ackOk", False, status, False)
        if is_backpressure_status(status):
            return FrameRoute("exempt", True, "ackNotApplied", True, status, False)
        if 400 <= status <= 499:
            return FrameRoute("exempt", True, "ackRejected", False, status, False)
        return FrameRoute("exempt", True, "errorAfterSend", False, status, False)
    if frame == "createResult":
        return FrameRoute("initiation", False, "tick", False, status, False)
    if frame == "activationResponse":
        return FrameRoute("activation", False, "tick", False, 200, False)
    if frame == "activationError":
        return FrameRoute("activation", False, "tick", False, status, False)
    return FrameRoute("exempt", False, "tick", False, status, True)


def settle_on_link_loss(c: CommandSettle) -> tuple[SettleOutput, CommandSettle]:
    """A command in flight when the link drops: sent -> unknown (slot released once, never
    completed, never resent); pending -> pending on REST; final -> unchanged."""
    return settle_step(c, "fallbackToRest")


def rest_resend_safe(kind: SettleKind, has_job_key: bool) -> bool:
    """May a port send a fresh REST command for one a lost link left unknown? Only
    complete / fail with a job key (a 404 then means it was already settled)."""
    return has_job_key and kind in ("complete", "fail")


@dataclass(frozen=True)
class FalconLinkState:
    phase: LinkPhase = "probing"
    base_ms: int = DEFAULT_LINK_BASE_MS
    cap_ms: int = DEFAULT_LINK_CAP_MS
    max_failures: int = DEFAULT_LINK_MAX_FAILURES
    # 0: never probe again after giving up.
    reprobe_ms: int = DEFAULT_LINK_REPROBE_MS
    min_up_ms: int = DEFAULT_LINK_MIN_UP_MS
    # False after "probeUnsupported" (stock gateway): never re-probed.
    supported: bool = True
    # Consecutive failed dials since the last stable link.
    failures: int = 0
    # The un-jittered reconnect backoff (0 after a stable link).
    backoff_ms: int = 0
    wait_min_ms: int = 0
    wait_max_ms: int = 0
    # When the current phase was entered (GATE_MS clock).
    since_ms: int = 0


@dataclass(frozen=True)
class LinkOutput:
    action: LinkAction = "none"
    # Up -> lost: every command sent on the link and not yet acknowledged goes through
    # settle_on_link_loss.
    fail_in_flight: bool = False
    # The next dial: a uniform draw in [wait_min_ms, wait_max_ms] after entering the phase.
    wait_min_ms: int = 0
    wait_max_ms: int = 0
    log_give_up: bool = False
    ignored: bool = False


def make_falcon_link(
    base_ms: int = DEFAULT_LINK_BASE_MS,
    cap_ms: int = DEFAULT_LINK_CAP_MS,
    max_failures: int = DEFAULT_LINK_MAX_FAILURES,
    reprobe_ms: int = DEFAULT_LINK_REPROBE_MS,
    min_up_ms: int = DEFAULT_LINK_MIN_UP_MS,
    now_ms: int = 0,
) -> FalconLinkState:
    return FalconLinkState(
        base_ms=base_ms,
        cap_ms=cap_ms,
        max_failures=max_failures,
        reprobe_ms=reprobe_ms,
        min_up_ms=min_up_ms,
        since_ms=now_ms,
    )


def next_link_backoff(link: FalconLinkState) -> int:
    """The reconnect backoff after one more failure: ``base_ms``, then x2 up to ``cap_ms``."""
    if link.backoff_ms == 0:
        return link.base_ms
    if link.backoff_ms > link.cap_ms // 2:
        return link.cap_ms
    return 2 * link.backoff_ms


def uses_falcon(link: FalconLinkState) -> bool:
    return link.phase == "up"


def link_step(
    link: FalconLinkState, event: LinkEvent, now_ms: int
) -> tuple[LinkOutput, FalconLinkState]:
    """Advance the Falcon link lifecycle; returns ``(output, next_state)``."""
    elapsed = elapsed_ms(now_ms, link.since_ms)
    action: LinkAction = "none"
    lose = False
    give_up = False
    new = link
    phase = link.phase
    if phase == "probing":
        if event == "probeOk":
            new = replace(
                link, phase="up", wait_min_ms=0, wait_max_ms=0, since_ms=now_ms
            )
            action = "useFalcon"
        elif event in ("probeRejected", "probeUnsupported"):
            again = event == "probeRejected"
            w = link.reprobe_ms if again else 0
            new = replace(
                link,
                phase="restOnly",
                supported=again,
                failures=0,
                backoff_ms=0,
                wait_min_ms=w,
                wait_max_ms=w,
                since_ms=now_ms,
            )
            action = "useRest"
    elif phase == "up":
        if event == "linkLost":
            nxt = next_link_backoff(link)
            new = replace(
                link,
                phase="lost",
                backoff_ms=nxt,
                wait_min_ms=jitter_min(nxt),
                wait_max_ms=nxt,
                since_ms=now_ms,
            )
            lose = True
        elif event == "tick" and elapsed >= link.min_up_ms:
            new = replace(link, failures=0, backoff_ms=0)
    elif phase == "lost":
        if event == "tick" and elapsed >= link.wait_min_ms:
            new = replace(
                link,
                phase="reconnecting",
                wait_min_ms=0,
                wait_max_ms=0,
                since_ms=now_ms,
            )
            action = "dial"
    elif phase == "reconnecting":
        if event == "reconnectOk":
            new = replace(link, phase="up", since_ms=now_ms)
            action = "useFalcon"
        elif event == "reconnectFailed":
            if link.failures + 1 >= link.max_failures:
                w = link.reprobe_ms if link.supported else 0
                new = replace(
                    link,
                    phase="restOnly",
                    failures=0,
                    backoff_ms=0,
                    wait_min_ms=w,
                    wait_max_ms=w,
                    since_ms=now_ms,
                )
                action = "useRest"
                give_up = True
            else:
                nxt = next_link_backoff(link)
                new = replace(
                    link,
                    phase="lost",
                    failures=link.failures + 1,
                    backoff_ms=nxt,
                    wait_min_ms=jitter_min(nxt),
                    wait_max_ms=nxt,
                    since_ms=now_ms,
                )
    elif (
        event == "tick"
        and link.supported
        and link.reprobe_ms > 0
        and elapsed >= link.reprobe_ms
    ):  # restOnly
        new = replace(
            link, phase="probing", wait_min_ms=0, wait_max_ms=0, since_ms=now_ms
        )
        action = "dial"
    changed = new is not link
    return (
        LinkOutput(
            action=action,
            fail_in_flight=lose,
            wait_min_ms=new.wait_min_ms,
            wait_max_ms=new.wait_max_ms,
            log_give_up=give_up,
            ignored=not changed,
        ),
        new,
    )


# --------------------------------------------------------------------------------------
# Transport pool (traces/transport_pool.json; Ada section 16)
# --------------------------------------------------------------------------------------

RECONNECT_COUNT_LAST = 1_000_000_000  # Reconnect_Count'Last
PoolCallKind = Literal["ordinary", "jobCommand"]


@dataclass(frozen=True)
class TransportPoolState:
    """What lies between "the kernel admitted this call" and "the bytes are on the wire".

    Wire capacity is ``connections * streams``; ``in_flight <= cap <= wire capacity``, so an
    admitted call always has a free stream and the HTTP library never queues it."""

    connections: int = 1
    streams: int = 1
    cap: int = 1
    overflow: InitiationOverflow = "failFast"
    max_wait_ms: int = 0
    in_flight: int = 0
    open: int = 0
    lost: int = 0
    orphaned: int = 0
    reconnects: int = 0


@dataclass(frozen=True)
class CallTiming:
    queued_ms: int = 0
    server_ms: int = 0


def wire_capacity(connections: int, streams: int) -> int:
    return connections * streams


def pool_size_for(cap: int, streams: int) -> int:
    """Connections needed to carry ``cap`` concurrent requests: ``ceil(cap / streams)``."""
    return -(-cap // streams)


def make_transport_pool(
    cap: int, streams: int, overflow: InitiationOverflow, max_wait_ms: int
) -> TransportPoolState:
    """A pool sized from the admission cap (the default)."""
    return TransportPoolState(
        pool_size_for(cap, streams), streams, cap, overflow, max_wait_ms
    )


def make_bounded_transport_pool(
    connections: int,
    streams: int,
    cap: int,
    overflow: InitiationOverflow,
    max_wait_ms: int,
) -> TransportPoolState:
    """Admission bounded to a fixed pool: ``cap = min(cap, wire capacity)``."""
    return TransportPoolState(
        connections,
        streams,
        min(cap, wire_capacity(connections, streams)),
        overflow,
        max_wait_ms,
    )


def live_in_flight(p: TransportPoolState) -> int:
    """Calls in flight on connections that are still open."""
    return p.in_flight - p.orphaned


def idle_streams(p: TransportPoolState) -> int:
    """Free streams on the connections that are open now."""
    return max(0, p.open * p.streams - live_in_flight(p))


def closed_orphans(p: TransportPoolState, calls: int) -> int:
    """Calls orphaned when one open connection closes (Ada ``Closed_Orphans``)."""
    live = live_in_flight(p)
    rest = (p.open - 1) * p.streams
    return max(min(calls, p.streams, live), live - rest if live > rest else 0)


def pool_acquire(
    p: TransportPoolState, waited_ms: int
) -> tuple[InitiationAdmission, bool, TransportPoolState]:
    """Ask to put one call on the wire: ``(admission, new_connection, next_state)``.

    A new connection is opened only when every open stream is busy; one opened to replace a
    closed connection counts as a reconnect."""
    if p.overflow == "block" and 0 < waited_ms and waited_ms >= p.max_wait_ms:
        return "rejected", False, p
    if p.in_flight < p.cap:
        if idle_streams(p) == 0:
            if p.lost > 0:
                p = replace(
                    p,
                    open=p.open + 1,
                    lost=p.lost - 1,
                    reconnects=min(p.reconnects + 1, RECONNECT_COUNT_LAST),
                    in_flight=p.in_flight + 1,
                )
            else:
                p = replace(p, open=p.open + 1, in_flight=p.in_flight + 1)
            return "admitted", True, p
        return "admitted", False, replace(p, in_flight=p.in_flight + 1)
    if p.overflow == "block" and waited_ms < p.max_wait_ms:
        return "wait", False, p
    return "rejected", False, p


def pool_release(
    p: TransportPoolState, on_closed_connection: bool = False
) -> TransportPoolState:
    """A call is done; its connection stays open (keep-alive). Clamps at 0."""
    if on_closed_connection and p.orphaned > 0:
        return replace(p, orphaned=p.orphaned - 1, in_flight=p.in_flight - 1)
    if p.in_flight > 0:
        return replace(
            p, in_flight=p.in_flight - 1, orphaned=min(p.orphaned, p.in_flight - 1)
        )
    return p


def pool_connection_closed(p: TransportPoolState, calls: int = 0) -> TransportPoolState:
    """An open connection closed; its ``calls`` stay admitted but hold no live stream."""
    if p.open > 0:
        return replace(
            p,
            orphaned=p.orphaned + closed_orphans(p, calls),
            open=p.open - 1,
            lost=p.lost + 1,
        )
    return p


def split_timing(
    admitted_at_ms: int, sent_at_ms: int, responded_at_ms: int
) -> CallTiming:
    """``queued_ms`` (admission -> bytes on the wire) and ``server_ms`` (wire -> response)."""
    return CallTiming(sent_at_ms - admitted_at_ms, responded_at_ms - sent_at_ms)


def pool_rejection_step(
    kind: PoolCallKind,
    attempt: int,
    now_ms: int,
    deadline_ms: int,
    base_ms: int,
    max_delay_ms: int,
) -> RetryDecision:
    """What follows a call the pool rejected locally (Ada ``Pool_Rejection_Step``).

    The rejected call was never sent. An ordinary request fails fast (``giveUp``,
    ``terminal``). A job command (complete / fail / throw error) is retried with the
    contract backoff while the retry would be sent before the job's lease deadline
    (``now_ms + delay < deadline_ms``); otherwise ``giveUp``, ``exhausted``. A deadline at or
    before ``now_ms`` (or unknown, passed as 0) never retries. ``attempt`` is the rejected
    attempt (1 = the first send); both clocks are the adapter's."""
    if kind == "ordinary":
        return RetryDecision(
            action="giveUp", reason="terminal", delay_ms=0, next_attempt=attempt
        )
    delay = retry_delay_ms(attempt, base_ms, max_delay_ms)
    if deadline_ms > now_ms and delay < deadline_ms - now_ms:
        return RetryDecision(
            action="retry",
            reason="none",
            delay_ms=delay,
            next_attempt=min(attempt + 1, ATTEMPT_COUNT_LAST),
        )
    return RetryDecision(
        action="giveUp", reason="exhausted", delay_ms=0, next_attempt=attempt
    )
