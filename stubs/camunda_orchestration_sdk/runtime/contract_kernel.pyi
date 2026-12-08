from __future__ import annotations

from dataclasses import dataclass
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
SLOT_COUNT_LAST = 10_000
GATE_MS_LAST = 1_000_000_000
GATE_GENERATION_LAST = 1_000_000_000
ATTEMPT_COUNT_LAST = 100

@dataclass(frozen=True)
class SlotState:
    capacity: int = 32
    in_flight: int = 0
    stopped: bool = False

def make_slot_state(capacity: int) -> SlotState: ...
def free_slots(s: SlotState) -> int: ...
def requested_batch_size(s: SlotState, permitted: int) -> int: ...
def reserve_slots(s: SlotState, count: int) -> tuple[int, SlotState]: ...
def release_slots(s: SlotState, count: int) -> tuple[bool, SlotState]: ...
def mark_stopped(s: SlotState) -> SlotState: ...
def is_drained(s: SlotState) -> bool: ...
@dataclass(frozen=True)
class BackpressureState:
    min_limit: int = 8
    max_limit: int = 32
    current_limit: int = 32
    healthy_streak: int = 0
    recovery_window: int = 16
    observe_only: bool = False

def activation_floor(capacity: int) -> int: ...
def make_backpressure(
    min_limit: int = 8,
    max_limit: int = 32,
    recovery_window: int = 16,
    observe_only: bool = False,
) -> BackpressureState: ...
def on_backpressure(b: BackpressureState) -> BackpressureState: ...
def on_healthy(b: BackpressureState) -> BackpressureState: ...

RpcKind = Literal["activate", "complete", "fail", "throw"]

def uses_backpressure_gate(rpc: RpcKind) -> bool: ...
def admits_rpc(b: BackpressureState, rpc: RpcKind, outstanding: int) -> bool: ...
def is_retryable_status(status: int) -> bool: ...
def is_backpressure_status(status: int) -> bool: ...
def is_job_command_retryable(status: int, request_sent: bool) -> bool: ...
def is_job_command_outcome_unknown(status: int, request_sent: bool) -> bool: ...
def retry_delay_ms(attempt: int, base_ms: int, max_delay_ms: int) -> int: ...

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
) -> RetryDecision: ...

LeaseStatus = Literal["held", "lost", "settled"]
SettleKind = Literal["complete", "fail", "throw"]

def may_settle(lease: LeaseStatus) -> bool: ...
def settle_lease(lease: LeaseStatus, kind: SettleKind) -> tuple[bool, LeaseStatus]: ...
def expire_lease(lease: LeaseStatus) -> LeaseStatus: ...

GateSeverity = Literal["healthy", "soft", "severe"]

@dataclass(frozen=True)
class PermitToken:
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

def elapsed_ms(now: int, since: int) -> int: ...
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
) -> HttpGateState: ...
def _scale_down(permits: int, num: int, den: int) -> int: ...
def _scale_up(permits: int, num: int, den: int) -> int: ...
def can_acquire(g: HttpGateState) -> bool: ...
def acquire_permit(g: HttpGateState) -> tuple[bool, PermitToken, HttpGateState]: ...
def release_permit(
    g: HttpGateState, token: PermitToken
) -> tuple[PermitToken, HttpGateState]: ...
def on_http_backpressure(g: HttpGateState, now_ms: int) -> HttpGateState: ...
def on_http_healthy(g: HttpGateState, now_ms: int) -> HttpGateState: ...
def gate_is_unlimited(g: HttpGateState) -> bool: ...
def gate_permits_max(g: HttpGateState) -> int: ...
def gate_snapshot(g: HttpGateState) -> GateSnapshot: ...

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

def _fail_retries(asked: int, job_retries: int) -> int: ...
def decide_handler(
    outcome: HandlerOutcome,
    kind: SettlementKind = "complete",
    ledger_terminal: bool = False,
    job_retries: int = 1,
    asked_retries: int = -1,
) -> HandlerDecision: ...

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
) -> CommandSettle: ...
def counts_as_completed(c: CommandSettle) -> bool: ...
def may_release_slot(c: CommandSettle) -> bool: ...
def may_send(c: CommandSettle) -> bool: ...
def may_retry(c: CommandSettle) -> bool: ...
def settle_step(
    c: CommandSettle, event: SettleEvent, elapsed: int = 0
) -> tuple[SettleOutput, CommandSettle]: ...
