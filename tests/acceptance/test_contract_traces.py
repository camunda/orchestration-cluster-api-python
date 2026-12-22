"""Replay the Camunda contract golden traces against the SDK's contract kernel (issue #517).

The traces are vendored verbatim from a pinned commit of
``camunda/orchestration-cluster-api-ada`` (see ``contract_traces/PINNED_COMMIT``, refreshed by
``scripts/vendor-contract-traces.sh``). For each case: construct the state from ``initial``,
apply each step's ``event``, and assert ``output`` and the next ``state`` match exactly. The
event carries every argument; this replay keeps no side stack and infers nothing from an
earlier step.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import pytest

from camunda_orchestration_sdk.runtime import contract_kernel as k

TRACES_DIR = Path(__file__).parent / "contract_traces"
TRACE_FILES = (
    "auth.json",
    "backpressure.json",
    "falcon_link.json",
    "handler.json",
    "http_gate.json",
    "initiation.json",
    "lease.json",
    "poll.json",
    "retry.json",
    "rpc_gate.json",
    "settle.json",
    "slots.json",
    "transport_pool.json",
)
# Not a step machine: replayed by test_defaults_trace below, against the SDK's own settings.
DEFAULTS_TRACE = "defaults.json"

Json = dict[str, Any]


# ---- state projections (kernel state -> trace JSON) -----------------------------------


def _slots_json(s: k.SlotState) -> Json:
    return {"capacity": s.capacity, "inFlight": s.in_flight, "stopped": s.stopped}


def _bp_json(b: k.BackpressureState) -> Json:
    return {
        "minLimit": b.min_limit,
        "maxLimit": b.max_limit,
        "currentLimit": b.current_limit,
        "healthyStreak": b.healthy_streak,
        "recoveryWindow": b.recovery_window,
        "observeOnly": b.observe_only,
    }


def _gate_json(g: k.HttpGateState) -> Json:
    return {
        "observeOnly": g.observe_only,
        "unlimited": g.unlimited,
        "permitsMax": g.permits_max,
        "inFlight": g.in_flight,
        "carried": g.carried,
        "floor": g.floor,
        "bootstrap": g.bootstrap,
        "severity": g.severity,
        "consecutive": g.consecutive,
        "lastEventMs": g.last_event_ms,
        "lastRecoverMs": g.last_recover_ms,
        "healthySinceMs": g.healthy_since_ms,
        "hasHealthySince": g.has_healthy_since,
        "generation": g.generation,
        "windowBackpressure": g.window_backpressure,
        "windowHealthy": g.window_healthy,
        "lastOutcomeMs": g.last_outcome_ms,
        "hasLastOutcome": g.has_last_outcome,
    }


def _gate_observe_json(g: k.HttpGateState) -> Json:
    snap = k.gate_snapshot(g)
    return {
        "unlimited": k.gate_is_unlimited(g),
        "permitsMax": snap.permits_max,
        "inFlight": g.in_flight,
        "severity": snap.severity,
        "consecutive": snap.consecutive,
    }


def _poll_json(p: k.PollState) -> Json:
    return {
        "pollIntervalMs": p.poll_interval_ms,
        "errorBaseMs": p.error_base_ms,
        "errorCapMs": p.error_cap_ms,
        "streak": p.streak,
        "backoffMs": p.backoff_ms,
        "pacing": p.pacing,
        "waitMinMs": p.wait_min_ms,
        "waitMaxMs": p.wait_max_ms,
    }


def _auth_json(a: k.AuthBackoffState) -> Json:
    return {
        "isRejected": a.is_rejected,
        "streak": a.streak,
        "windowMs": a.window_ms,
        "windowStartMs": a.window_start_ms,
        "probeTaken": a.probe_taken,
        "lastLogMs": a.last_log_ms,
    }


def _settle_json(c: k.CommandSettle) -> Json:
    return {
        "phase": c.phase,
        "transport": c.transport,
        "attempted": c.attempted,
        "released": c.released,
        "completed": c.completed,
    }


def _token_json(t: k.PermitToken) -> Json:
    return {"counted": t.counted, "generation": t.generation}


# ---- machines: (initial) -> state; (state, event) -> (output, state) ---------------------


def _slots(state: k.SlotState, ev: Json) -> tuple[Json, k.SlotState]:
    t = ev["type"]
    if t == "observe":
        return {"freeSlots": k.free_slots(state), "isDrained": k.is_drained(state)}, state
    if t == "requestedBatchSize":
        return {"requestedBatchSize": k.requested_batch_size(state, ev["permitted"])}, state
    if t == "reserve":
        taken, state = k.reserve_slots(state, ev["count"])
        return {"taken": taken}, state
    if t == "release":
        wake, state = k.release_slots(state, ev["count"])
        return {"wakePoller": wake}, state
    if t == "markStopped":
        return {}, k.mark_stopped(state)
    raise AssertionError(f"unknown slots event {t}")


def _backpressure(state: k.BackpressureState, ev: Json) -> tuple[Json, k.BackpressureState]:
    t = ev["type"]
    if t == "observe":
        return {}, state
    if t == "backpressure":
        return {}, k.on_backpressure(state)
    if t == "healthy":
        return {}, k.on_healthy(state)
    if t == "admits":
        rpc = ev["rpc"]
        return {
            "usesBackpressureGate": k.uses_backpressure_gate(rpc),
            "admitted": k.admits_rpc(state, rpc, ev["outstanding"]),
        }, state
    raise AssertionError(f"unknown backpressure event {t}")


def _lease(state: k.LeaseStatus, ev: Json) -> tuple[Json, k.LeaseStatus]:
    t = ev["type"]
    if t == "observe":
        return {"maySettle": k.may_settle(state)}, state
    if t == "settle":
        permitted, state = k.settle_lease(state, ev["kind"])
        return {"permitted": permitted}, state
    if t == "expire":
        return {}, k.expire_lease(state)
    raise AssertionError(f"unknown lease event {t}")


def _retry(initial: Json) -> Callable[[None, Json], tuple[Json, None]]:
    def step(state: None, ev: Json) -> tuple[Json, None]:
        t = ev["type"]
        if t == "classifyStatus":
            s = ev["status"]
            return {
                "isRetryable": k.is_retryable_status(s),
                "isBackpressure": k.is_backpressure_status(s),
                "notApplied": k.is_not_applied_status(s),
                "outcomeUnknown": k.is_outcome_unknown_status(s),
            }, state
        if t == "classifyJobCommand":
            s, sent = ev["status"], ev["requestSent"]
            return {
                "retryable": k.is_job_command_retryable(s, sent),
                "outcomeUnknown": k.is_job_command_outcome_unknown(s, sent),
            }, state
        if t == "retryDelay":
            return {
                "delayMs": k.retry_delay_ms(ev["attempt"], initial["baseMs"], initial["maxDelayMs"])
            }, state
        if t == "step":
            d = k.retry_step(
                initial["class"],
                ev["attempt"],
                ev["status"],
                ev["requestSent"],
                initial["maxAttempts"],
                initial["baseMs"],
                initial["maxDelayMs"],
                command=ev["command"],
                fenced=ev["fenced"],
                saw_unknown=ev["sawUnknown"],
                within_cutoff=ev["withinCutoff"],
                idempotent=ev["idempotent"],
                retry_unknown_outcome=ev["retryUnknownOutcome"],
            )
            return _decision_json(d), state
        raise AssertionError(f"unknown retry event {t}")

    return step


def _http_gate(state: k.HttpGateState, ev: Json) -> tuple[Json, k.HttpGateState]:
    t = ev["type"]
    if t == "observe":
        return _gate_observe_json(state), state
    if t == "floorBackoff":
        fb = k.gate_floor_backoff(state)
        return {"atFloor": k.gate_at_floor(state), "minMs": fb.min_ms, "maxMs": fb.max_ms}, state
    if t == "acquire":
        acquired, token, state = k.acquire_permit(state)
        return {"acquired": acquired, "token": _token_json(token)}, state
    if t == "release":
        # The event names the token as it was before the call.
        token, state = k.release_permit(state, k.PermitToken(ev["counted"], ev["generation"]))
        return {"token": _token_json(token)}, state
    if t == "backpressure":
        return {}, k.on_http_backpressure(state, ev["nowMs"])
    if t == "healthy":
        return {}, k.on_http_healthy(state, ev["nowMs"])
    raise AssertionError(f"unknown httpGate event {t}")


def _decision_json(d: k.RetryDecision) -> Json:
    return {
        "action": d.action,
        "reason": d.reason,
        "delayMs": d.delay_ms,
        "nextAttempt": d.next_attempt,
    }


def _poll(state: k.PollState, ev: Json) -> tuple[Json, k.PollState]:
    t = ev["type"]
    if t == "shouldRepoll":
        slots = k.SlotState(ev["capacity"], ev["inFlight"], ev["stopped"])
        return {"shouldRepoll": k.should_repoll(slots)}, state
    if t == "activateOk":
        out, state = k.poll_step(state, "activateOk", n_jobs=ev["nJobs"])
    elif t == "activateError":
        out, state = k.poll_step(state, "activateError", error_class=ev["class"])
    elif t == "tick":
        out, state = k.poll_step(state, "tick", elapsed=ev["elapsedMs"])
    else:
        raise AssertionError(f"unknown poll event {t}")
    return {"minMs": out.min_ms, "maxMs": out.max_ms, "pacing": out.pacing, "ready": out.ready}, state


def _auth(state: k.AuthBackoffState, ev: Json) -> tuple[Json, k.AuthBackoffState]:
    out, state = k.auth_step(state, ev["type"], ev["nowMs"])
    return {
        "probeAllowed": out.probe_allowed,
        "logRejected": out.log_rejected,
        "logRecovered": out.log_recovered,
        "logReminder": out.log_reminder,
        "waitMs": out.wait_ms,
    }, state


InitiationState = tuple[k.InitiationLimiterState, k.HttpGateState]


def _initiation(initial: Json) -> Callable[[InitiationState, Json], tuple[Json, InitiationState]]:
    def step(state: InitiationState, ev: Json) -> tuple[Json, InitiationState]:
        lim, gate = state
        t = ev["type"]
        if t == "acquire":
            admission, lim = k.initiation_acquire(lim, ev["waitedMs"])
            return {"admission": admission}, (lim, gate)
        if t == "release":
            return {}, (k.initiation_release(lim), gate)
        if t == "step":
            d = k.initiation_step(
                ev["attempt"],
                ev["status"],
                ev["requestSent"],
                initial["maxAttempts"],
                initial["baseMs"],
                initial["maxDelayMs"],
                saw_unknown=ev["sawUnknown"],
                retry_unknown_outcome=ev["retryUnknownOutcome"],
                retry_backpressure=ev["retryBackpressure"],
            )
            return _decision_json(d), (lim, gate)
        if t == "outcome":
            route = k.route_of(ev["class"])
            gate = k.route_outcome(gate, ev["class"], ev["status"], ev["nowMs"])
            return {"route": route}, (lim, gate)
        raise AssertionError(f"unknown initiation event {t}")

    return step


def _initiation_json(state: InitiationState) -> Json:
    lim, gate = state
    return {
        "enabled": lim.enabled,
        "cap": lim.cap,
        "overflow": lim.overflow,
        "maxWaitMs": lim.max_wait_ms,
        "inFlight": lim.in_flight,
        "activationGate": _gate_observe_json(gate),
    }


def _handler(state: None, ev: Json) -> tuple[Json, None]:
    assert ev["type"] == "decide"
    d = k.decide_handler(
        ev["outcome"],
        ev["kind"],
        ev["ledgerTerminal"],
        ev["jobRetries"],
        ev["askedRetries"],
    )
    return {
        "command": d.command,
        "retries": d.retries,
        "reason": d.reason,
        "suppressed": d.suppressed,
    }, state


def _settle(state: k.CommandSettle, ev: Json) -> tuple[Json, k.CommandSettle]:
    out, state = k.settle_step(state, ev["type"], ev.get("elapsedMs", 0))
    return {
        "releaseSlot": out.release_slot,
        "countCompleted": out.count_completed,
        "ignored": out.ignored,
        "countsAsCompleted": k.counts_as_completed(state),
        "mayReleaseSlot": k.may_release_slot(state),
        "maySend": k.may_send(state),
        "mayRetry": k.may_retry(state),
    }, state


def _machine(
    name: str, initial: Json
) -> tuple[Any, Callable[[Any, Json], tuple[Json, Any]], Callable[[Any], Json]]:
    """(initial state, step, project-state-to-json) for a trace file's machine."""
    if name == "slots":
        return k.make_slot_state(initial["capacity"]), _slots, _slots_json
    if name in ("backpressure", "rpcGate"):
        b = k.make_backpressure(
            initial["minLimit"],
            initial["maxLimit"],
            initial["recoveryWindow"],
            initial.get("observeOnly", False),
        )
        return b, _backpressure, _bp_json
    if name == "lease":
        held: k.LeaseStatus = "held"
        return held, _lease, lambda lease: {"lease": lease}
    if name == "retry":
        return None, _retry(initial), lambda _s: {}
    if name == "httpGate":
        return k.make_http_gate(initial["observeOnly"]), _http_gate, _gate_json
    if name == "handler":
        return None, _handler, lambda _s: {}
    if name == "settle":
        c = k.make_command_settle(initial["transport"], initial["ackTimeoutMs"])
        return c, _settle, _settle_json
    if name == "poll":
        p = k.make_poll(initial["pollIntervalMs"], initial["errorBaseMs"], initial["errorCapMs"])
        return p, _poll, _poll_json
    if name == "auth":
        a = k.make_auth_backoff(initial["baseMs"], initial["capMs"], initial["reminderMs"])
        return a, _auth, _auth_json
    if name == "initiation":
        lim = k.make_initiation_limiter(
            initial["enabled"], initial["cap"], initial["overflow"], initial["maxWaitMs"]
        )
        state: InitiationState = (lim, k.make_http_gate())
        return state, _initiation(initial), _initiation_json
    if name == "transportPool":
        if initial["sizing"] == "fromCap":
            pool = k.make_transport_pool(
                initial["cap"],
                initial["streamsPerConnection"],
                initial["overflow"],
                initial["maxWaitMs"],
            )
        else:
            pool = k.make_bounded_transport_pool(
                initial["connections"],
                initial["streamsPerConnection"],
                initial["cap"],
                initial["overflow"],
                initial["maxWaitMs"],
            )
        return pool, _transport_pool, _pool_json
    if name == "falconLink":
        link = k.make_falcon_link(
            initial["baseMs"],
            initial["capMs"],
            initial["maxFailures"],
            initial["reprobeMs"],
            initial["minUpMs"],
            initial["nowMs"],
        )
        return link, _falcon_link, _link_json
    raise AssertionError(f"unknown machine {name}")


def _pool_json(p: k.TransportPoolState) -> Json:
    return {
        "connections": p.connections,
        "streamsPerConnection": p.streams,
        "wireCapacity": k.wire_capacity(p.connections, p.streams),
        "cap": p.cap,
        "overflow": p.overflow,
        "maxWaitMs": p.max_wait_ms,
        "inFlight": p.in_flight,
        "openConnections": p.open,
        "lostConnections": p.lost,
        "orphanedCalls": p.orphaned,
        "idleStreams": k.idle_streams(p),
        "reconnects": p.reconnects,
    }


def _transport_pool(state: k.TransportPoolState, ev: Json) -> tuple[Json, k.TransportPoolState]:
    t = ev["type"]
    if t == "acquire":
        admission, new_connection, state = k.pool_acquire(state, ev["waitedMs"])
        return {"admission": admission, "newConnection": new_connection}, state
    if t == "release":
        return {}, k.pool_release(state, ev["onClosedConnection"])
    if t == "connectionClosed":
        return {}, k.pool_connection_closed(state, ev["callsOnConnection"])
    if t == "timing":
        timing = k.split_timing(ev["admittedAtMs"], ev["sentAtMs"], ev["respondedAtMs"])
        return {"queuedMs": timing.queued_ms, "serverMs": timing.server_ms}, state
    if t == "rejectionStep":
        d = k.pool_rejection_step(
            ev["kind"], ev["attempt"], ev["nowMs"], ev["deadlineMs"], ev["baseMs"], ev["maxDelayMs"]
        )
        return _decision_json(d), state
    raise AssertionError(f"unknown transportPool event {t}")


def _link_json(link: k.FalconLinkState) -> Json:
    return {
        "phase": link.phase,
        "supported": link.supported,
        "failures": link.failures,
        "backoffMs": link.backoff_ms,
        "waitMinMs": link.wait_min_ms,
        "waitMaxMs": link.wait_max_ms,
        "sinceMs": link.since_ms,
        "usesFalcon": k.uses_falcon(link),
    }


# The trace spells the exempt route "nowhere" (Ada's To_Nowhere); route_of says "none".
_FRAME_ROUTE_NAMES: dict[str, str] = {"httpGate": "httpGate", "caller": "caller", "none": "nowhere"}


def _falcon_link(state: k.FalconLinkState, ev: Json) -> tuple[Json, k.FalconLinkState]:
    t = ev["type"]
    if t == "mapFrame":
        r = k.map_frame(ev["frame"], ev["status"])
        return {
            "class": r.signal_class,
            "route": _FRAME_ROUTE_NAMES[k.route_of(r.signal_class)],
            "hasSettle": r.has_settle,
            "settle": r.settle if r.has_settle else None,
            "fallback": r.fallback,
            "status": r.status,
            "loseLink": r.lose_link,
        }, state
    if t == "settleOnLinkLoss":
        c = k.make_command_settle("falcon")
        if ev["commandPhase"] == "sent":
            _, c = k.settle_step(c, "send")
        else:
            assert ev["commandPhase"] == "pending", ev
        out, c = k.settle_on_link_loss(c)
        return {
            "phase": c.phase,
            "transport": c.transport,
            "releaseSlot": out.release_slot,
            "countCompleted": out.count_completed,
            "restResendSafe": k.rest_resend_safe(ev["kind"], ev["hasJobKey"]),
        }, state
    out, state = k.link_step(state, t, ev["nowMs"])
    return {
        "action": out.action,
        "failInFlight": out.fail_in_flight,
        "waitMinMs": out.wait_min_ms,
        "waitMaxMs": out.wait_max_ms,
        "logGiveUp": out.log_give_up,
        "ignored": out.ignored,
    }, state


def _cases() -> list[Any]:
    params: list[Any] = []
    for fname in TRACE_FILES:
        doc = json.loads((TRACES_DIR / fname).read_text())
        for case in doc["cases"]:
            params.append(pytest.param(doc["machine"], case, id=f"{fname}::{case['name']}"))
    return params


def test_every_trace_file_is_replayed() -> None:
    vendored = {p.name for p in TRACES_DIR.glob("*.json")} - {"schema.json"}
    assert vendored == set(TRACE_FILES) | {DEFAULTS_TRACE}
    assert (TRACES_DIR / "PINNED_COMMIT").read_text().strip()


def test_vendor_script_lists_the_replayed_traces() -> None:
    """The vendor script copies exactly the trace files this replay covers."""
    script = (Path(__file__).parents[2] / "scripts" / "vendor-contract-traces.sh").read_text()
    body = script.split("TRACES=(", 1)[1].split(")", 1)[0]
    assert tuple(body.split()) == tuple(sorted((*TRACE_FILES, DEFAULTS_TRACE)))


@pytest.mark.parametrize(("machine", "case"), _cases())
def test_replay_trace(machine: str, case: Json) -> None:
    state, step, project = _machine(machine, case["initial"])
    for i, s in enumerate(case["steps"]):
        output, state = step(state, s["event"])
        expected_state = dict(s["state"])
        if machine == "httpGate":
            expected_state.setdefault("generation", 0)  # optional; absent means 0
        assert output == s["output"], f"step {i} {s['event']}: output"
        assert project(state) == expected_state, f"step {i} {s['event']}: state"


# ---- defaults conformance (traces/defaults.json) ---------------------------------------
#
# Each case: resolve one Ada configuration key in a clean environment (no CAMUNDA_*
# variables) except, when ``env`` is set, that one variable. The adapter below maps every
# key onto the setting the SDK actually resolves. A key (or a single case) this SDK does not
# match is an explicit, reviewed exception with its reason, never a silent skip, and an
# exception the trace no longer exercises fails, so the list cannot go stale. The
# divergences were reviewed in https://github.com/camunda/orchestration-cluster-api-python/issues/704.

# Keys this SDK does not expose, or exposes with a different default.
DEFAULTS_KEY_EXCEPTIONS: dict[str, str] = {
    # Accepted divergence: raising the default to 32 would triple handler concurrency
    # for existing users. Recorded in Ada: https://github.com/camunda/orchestration-cluster-api-ada/issues/126
    "worker.maxJobsActive": "the SDK keeps max_concurrent_jobs at 10, not 32 (accepted)",
    # Tracked: https://github.com/camunda/orchestration-cluster-api-python/issues/706
    "auth.backoffBaseMs": "worker does not use the kernel auth backoff yet (#706)",
    "auth.backoffCapMs": "worker does not use the kernel auth backoff yet (#706)",
    # Not applicable. Recorded in Ada: https://github.com/camunda/orchestration-cluster-api-ada/issues/126
    "worker.commandAckTimeoutMs": "not applicable: REST-only worker has no command ack",
}
# Single cases of an otherwise mapped key that this SDK resolves differently.
# Accepted divergence: a silent fallback would hide a configuration mistake.
# Recorded in Ada: https://github.com/camunda/orchestration-cluster-api-ada/issues/126
DEFAULTS_CASE_EXCEPTIONS: dict[str, str] = {
    "env/initiation.retryBackpressure=maybe": (
        "an unparseable CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE is a configuration error, "
        "not the default (accepted)"
    ),
    "env/call.retryUnknownOutcome=maybe": (
        "an unparseable CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME is a configuration error, "
        "not the default (accepted)"
    ),
}

_UNFENCED_NAMES: dict[str, str] = {"off": "Off", "within-lease": "Within_Lease"}
_OVERFLOW_NAMES: dict[str, str] = {"FAIL_FAST": "Fail_Fast", "BLOCK": "Block"}


def _resolve_default(key: str, env: dict[str, str]) -> Any:
    """The SDK's resolved value for an Ada defaults key, spelled as the trace spells it."""
    from camunda_orchestration_sdk.runtime import http_retry
    from camunda_orchestration_sdk.runtime.configuration_resolver import (
        ConfigurationResolver,
        read_environment,
    )
    from camunda_orchestration_sdk.runtime import backpressure
    from camunda_orchestration_sdk.runtime.job_worker import (
        JobWorker,
        WorkerConfig,
        resolve_worker_config,
    )

    effective = ConfigurationResolver(read_environment(env)).resolve().effective
    worker = resolve_worker_config(
        WorkerConfig(job_type="defaults-replay", job_timeout_milliseconds=1000), effective
    )
    link = k.make_falcon_link()
    table: dict[str, Callable[[], Any]] = {
        "worker.pollIntervalMs": lambda: round(JobWorker._idle_poll_wait_s * 1000),
        "worker.pollErrorBaseMs": lambda: JobWorker._activation_backoff_base_ms,
        "worker.pollErrorCapMs": lambda: JobWorker._activation_backoff_max_ms,
        "jobCommandRetry.unfencedFailAndError": lambda: _UNFENCED_NAMES[
            str(worker.job_command_retry_unfenced_fail_and_error)
        ],
        "jobCommandRetry.leaseMarginMs": lambda: worker.job_command_retry_lease_margin_ms,
        "call.maxAttempts": lambda: http_retry.resolve_max_attempts(
            effective.CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS
        ),
        "call.retryBaseMs": lambda: http_retry.HTTP_RETRY_BASE_MS,
        "call.retryMaxMs": lambda: http_retry.HTTP_RETRY_MAX_DELAY_MS,
        # Read the live HTTP gate's adapter values, not kernel constants, so a
        # change to the backoff the SDK actually applies breaks this replay.
        "gate.floorBackoffBaseMs": lambda: round(backpressure._BACKOFF_INITIAL_S * 1000),
        "gate.floorBackoffCapMs": lambda: round(backpressure._BACKOFF_MAX_S * 1000),
        "initiation.retryBackpressure": lambda: effective.CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE,
        "initiation.maxInFlight": lambda: effective.CAMUNDA_SDK_INITIATION_MAX_IN_FLIGHT,
        "initiation.overflow": lambda: _OVERFLOW_NAMES[effective.CAMUNDA_SDK_INITIATION_OVERFLOW],
        "initiation.maxWaitMs": lambda: effective.CAMUNDA_SDK_INITIATION_MAX_WAIT_MS,
        "call.retryUnknownOutcome": lambda: effective.CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME,
        "falcon.reconnectBaseMs": lambda: link.base_ms,
        "falcon.reconnectCapMs": lambda: link.cap_ms,
        "falcon.maxFailures": lambda: link.max_failures,
        "falcon.reprobeMs": lambda: link.reprobe_ms,
        "falcon.minUpMs": lambda: link.min_up_ms,
    }
    assert key in table, f"defaults key {key!r} is neither mapped nor a listed exception"
    return table[key]()


def _defaults_cases() -> list[Json]:
    doc = json.loads((TRACES_DIR / DEFAULTS_TRACE).read_text())
    assert doc["machine"] == "defaults"
    return doc["cases"]


def test_defaults_exceptions_are_current() -> None:
    cases = _defaults_cases()
    keys = {c["key"] for c in cases}
    names = {c["name"] for c in cases}
    assert set(DEFAULTS_KEY_EXCEPTIONS) <= keys, "stale key exception"
    assert set(DEFAULTS_CASE_EXCEPTIONS) <= names, "stale case exception"


@pytest.mark.parametrize("case", _defaults_cases(), ids=lambda c: c["name"])
def test_defaults_trace(case: Json, monkeypatch: pytest.MonkeyPatch) -> None:
    if case["key"] in DEFAULTS_KEY_EXCEPTIONS:
        pytest.skip(f"reviewed divergence: {DEFAULTS_KEY_EXCEPTIONS[case['key']]}")
    if case["name"] in DEFAULTS_CASE_EXCEPTIONS:
        pytest.skip(f"reviewed divergence: {DEFAULTS_CASE_EXCEPTIONS[case['name']]}")
    import os

    for name in list(os.environ):
        if name.startswith(("CAMUNDA_", "ZEEBE_")):
            monkeypatch.delenv(name)
    env: dict[str, str] = {}
    if case["env"] is not None:
        env[case["env"]["name"]] = case["env"]["value"]
    expect = case["expect"]
    if expect.get("error"):
        with pytest.raises(ValueError):  # pydantic ValidationError
            _resolve_default(case["key"], env)
        return
    value = _resolve_default(case["key"], env)
    assert value == expect["value"] and type(value) is type(expect["value"])
