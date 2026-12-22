from __future__ import annotations

from dataclasses import dataclass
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
def is_not_applied_status(status: int) -> bool: ...
def is_outcome_unknown_status(status: int) -> bool: ...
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
    idempotent: bool = True,
    retry_unknown_outcome: bool = False,
) -> RetryDecision: ...

LeaseStatus = Literal["held", "lost", "settled"]
SettleKind = Literal["complete", "fail", "throw"]

def may_settle(lease: LeaseStatus) -> bool: ...
def settle_lease(lease: LeaseStatus, kind: SettleKind) -> tuple[bool, LeaseStatus]: ...
def expire_lease(lease: LeaseStatus) -> LeaseStatus: ...

GateSeverity = Literal["healthy", "soft", "severe"]
MIN_RATIO_SAMPLES = 10
LOW_RATIO_PERCENT = 10
WINDOW_IDLE_RESET_MS = 10_000
WINDOW_COUNT_LAST = 1_000_000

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
def _count_outcome(g: HttpGateState, is_bp: bool) -> HttpGateState: ...
def _clear_healthy_since(g: HttpGateState) -> HttpGateState: ...
def _judge_window(g: HttpGateState) -> tuple[bool, bool, HttpGateState]: ...
def _begin_outcome(g: HttpGateState, now_ms: int) -> HttpGateState: ...
def _judge_unlimited_window(g: HttpGateState, now_ms: int) -> HttpGateState: ...
def on_http_backpressure(g: HttpGateState, now_ms: int) -> HttpGateState: ...
def _grow_low(g: HttpGateState) -> int: ...
def _maybe_recover(g: HttpGateState, now_ms: int) -> HttpGateState: ...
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

ActivateErrorClass = Literal["transient", "auth"]
PollEvent = Literal["activateOk", "activateError", "tick"]
PollPacing = Literal["immediate", "empty", "error", "authHold"]
ERROR_STREAK_LAST = 100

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

def classify_activate_error(status: int) -> ActivateErrorClass: ...
def make_poll(
    poll_interval_ms: int = 0, error_base_ms: int = 2_000, error_cap_ms: int = 60_000
) -> PollState: ...
def jitter_min(d: int) -> int: ...
def should_repoll(s: SlotState) -> bool: ...
def poll_step(
    p: PollState,
    event: PollEvent,
    n_jobs: int = 0,
    error_class: ActivateErrorClass = "transient",
    elapsed: int = 0,
) -> tuple[PollOutput, PollState]: ...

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
) -> AuthBackoffState: ...
def auth_window_open(a: AuthBackoffState, now_ms: int) -> bool: ...
def auth_step(
    a: AuthBackoffState, event: AuthEvent, now_ms: int
) -> tuple[AuthOutput, AuthBackoffState]: ...

DEFAULT_FLOOR_BACKOFF_BASE_MS = 25
DEFAULT_FLOOR_BACKOFF_CAP_MS = 2_000

@dataclass(frozen=True)
class FloorBackoff:
    min_ms: int = 0
    max_ms: int = 0

def gate_at_floor(g: HttpGateState) -> bool: ...
def gate_floor_backoff(
    g: HttpGateState,
    base_ms: int = DEFAULT_FLOOR_BACKOFF_BASE_MS,
    cap_ms: int = DEFAULT_FLOOR_BACKOFF_CAP_MS,
) -> FloorBackoff: ...

SignalClass = Literal["activation", "initiation", "exempt"]
SignalRoute = Literal["httpGate", "caller", "none"]
InitiationOverflow = Literal["failFast", "block"]
InitiationAdmission = Literal["admitted", "wait", "rejected"]
DEFAULT_INITIATION_CAP = 256

def route_of(signal_class: SignalClass) -> SignalRoute: ...
def route_outcome(
    g: HttpGateState, signal_class: SignalClass, status: int, now_ms: int
) -> HttpGateState: ...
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
) -> InitiationLimiterState: ...
def initiation_acquire(
    lim: InitiationLimiterState, waited_ms: int
) -> tuple[InitiationAdmission, InitiationLimiterState]: ...
def initiation_release(lim: InitiationLimiterState) -> InitiationLimiterState: ...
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
) -> RetryDecision: ...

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
    signal_class: SignalClass = "exempt"
    has_settle: bool = False
    settle: SettleEvent = "tick"
    fallback: bool = False
    status: int = 0
    lose_link: bool = False

def map_frame(frame: FalconFrame, status: int) -> FrameRoute: ...
def settle_on_link_loss(c: CommandSettle) -> tuple[SettleOutput, CommandSettle]: ...
def rest_resend_safe(kind: SettleKind, has_job_key: bool) -> bool: ...
@dataclass(frozen=True)
class FalconLinkState:
    phase: LinkPhase = "probing"
    base_ms: int = DEFAULT_LINK_BASE_MS
    cap_ms: int = DEFAULT_LINK_CAP_MS
    max_failures: int = DEFAULT_LINK_MAX_FAILURES
    reprobe_ms: int = DEFAULT_LINK_REPROBE_MS
    min_up_ms: int = DEFAULT_LINK_MIN_UP_MS
    supported: bool = True
    failures: int = 0
    backoff_ms: int = 0
    wait_min_ms: int = 0
    wait_max_ms: int = 0
    since_ms: int = 0

@dataclass(frozen=True)
class LinkOutput:
    action: LinkAction = "none"
    fail_in_flight: bool = False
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
) -> FalconLinkState: ...
def next_link_backoff(link: FalconLinkState) -> int: ...
def uses_falcon(link: FalconLinkState) -> bool: ...
def link_step(
    link: FalconLinkState, event: LinkEvent, now_ms: int
) -> tuple[LinkOutput, FalconLinkState]: ...

RECONNECT_COUNT_LAST = 1_000_000_000
PoolCallKind = Literal["ordinary", "jobCommand"]

@dataclass(frozen=True)
class TransportPoolState:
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

def wire_capacity(connections: int, streams: int) -> int: ...
def pool_size_for(cap: int, streams: int) -> int: ...
def make_transport_pool(
    cap: int, streams: int, overflow: InitiationOverflow, max_wait_ms: int
) -> TransportPoolState: ...
def make_bounded_transport_pool(
    connections: int,
    streams: int,
    cap: int,
    overflow: InitiationOverflow,
    max_wait_ms: int,
) -> TransportPoolState: ...
def live_in_flight(p: TransportPoolState) -> int: ...
def idle_streams(p: TransportPoolState) -> int: ...
def closed_orphans(p: TransportPoolState, calls: int) -> int: ...
def pool_acquire(
    p: TransportPoolState, waited_ms: int
) -> tuple[InitiationAdmission, bool, TransportPoolState]: ...
def pool_release(
    p: TransportPoolState, on_closed_connection: bool = False
) -> TransportPoolState: ...
def pool_connection_closed(
    p: TransportPoolState, calls: int = 0
) -> TransportPoolState: ...
def split_timing(
    admitted_at_ms: int, sent_at_ms: int, responded_at_ms: int
) -> CallTiming: ...
def pool_rejection_step(
    kind: PoolCallKind,
    attempt: int,
    now_ms: int,
    deadline_ms: int,
    base_ms: int,
    max_delay_ms: int,
) -> RetryDecision: ...
