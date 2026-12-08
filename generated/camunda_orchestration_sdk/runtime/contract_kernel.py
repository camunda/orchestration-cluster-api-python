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
    "GATE_GENERATION_LAST",
    "GATE_MS_LAST",
    "SLOT_COUNT_LAST",
    "BackpressureState",
    "CallClass",
    "CommandSettle",
    "GateSeverity",
    "GateSnapshot",
    "GiveUpReason",
    "HandlerCommand",
    "HandlerDecision",
    "HandlerOutcome",
    "HandlerReason",
    "HttpGateState",
    "LeaseStatus",
    "PermitToken",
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
    "SlotState",
    "acquire_permit",
    "activation_floor",
    "admits_rpc",
    "can_acquire",
    "counts_as_completed",
    "decide_handler",
    "elapsed_ms",
    "expire_lease",
    "free_slots",
    "gate_is_unlimited",
    "gate_permits_max",
    "gate_snapshot",
    "is_backpressure_status",
    "is_drained",
    "is_job_command_outcome_unknown",
    "is_job_command_retryable",
    "is_retryable_status",
    "make_backpressure",
    "make_command_settle",
    "make_http_gate",
    "make_slot_state",
    "mark_stopped",
    "may_release_slot",
    "may_retry",
    "may_send",
    "may_settle",
    "on_backpressure",
    "on_healthy",
    "on_http_backpressure",
    "on_http_healthy",
    "release_permit",
    "release_slots",
    "requested_batch_size",
    "reserve_slots",
    "retry_delay_ms",
    "retry_step",
    "settle_lease",
    "settle_step",
    "uses_backpressure_gate",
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
) -> RetryDecision:
    """One retry decision for an ordinary call or a job command (Ada ``Step``)."""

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


def on_http_backpressure(g: HttpGateState, now_ms: int) -> HttpGateState:
    consecutive = g.consecutive + 1
    g = replace(
        g,
        last_event_ms=now_ms,
        has_healthy_since=False,
        healthy_since_ms=0,
        consecutive=consecutive,
    )
    if g.observe_only:
        if g.consecutive >= g.severe_threshold:
            return replace(g, severity="severe")
        if g.severity == "healthy":
            return replace(g, severity="soft")
        return g
    if g.unlimited:
        g = replace(
            g, permits_max=g.bootstrap, unlimited=False, generation=g.generation + 1
        )
    if g.consecutive >= g.severe_threshold:
        g = replace(g, severity="severe")
        nxt = _scale_down(g.permits_max, g.severe_num, g.severe_den)
    elif g.severity == "healthy":
        g = replace(g, severity="soft")
        nxt = _scale_down(g.permits_max, g.soft_num, g.soft_den)
    else:
        nxt = _scale_down(g.permits_max, g.soft_num, g.soft_den)
    if nxt < g.floor:
        nxt = g.floor
    if nxt < g.permits_max:
        kept = min(g.in_flight, nxt)
        surplus = g.in_flight - kept
        g = replace(g, in_flight=kept, carried=g.carried + surplus, permits_max=nxt)
    return g


def on_http_healthy(g: HttpGateState, now_ms: int) -> HttpGateState:
    if g.observe_only or g.unlimited:
        return g
    if elapsed_ms(now_ms, g.last_recover_ms) < g.recovery_interval:
        return g
    g = replace(g, last_recover_ms=now_ms)
    quiet = elapsed_ms(now_ms, g.last_event_ms) > g.decay_quiet_ms
    if quiet:
        if g.severity == "severe":
            g = replace(g, severity="soft")
        elif g.severity == "soft":
            g = replace(
                g,
                severity="healthy",
                has_healthy_since=True,
                healthy_since_ms=now_ms,
                consecutive=0,
            )
    if g.severity != "healthy":
        if g.permits_max < g.bootstrap:
            if g.permits_max <= SLOT_COUNT_LAST - g.recovery_step:
                grown = g.permits_max + g.recovery_step
            else:
                grown = SLOT_COUNT_LAST
            if grown > g.bootstrap:
                grown = g.bootstrap
            g = replace(g, permits_max=grown)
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
        )
    if g.grow_enabled:
        g = replace(g, permits_max=_scale_up(g.permits_max, g.grow_num, g.grow_den))
    return g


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
