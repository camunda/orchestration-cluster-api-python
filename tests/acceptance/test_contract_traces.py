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


def _cases() -> list[Any]:
    params: list[Any] = []
    for fname in TRACE_FILES:
        doc = json.loads((TRACES_DIR / fname).read_text())
        for case in doc["cases"]:
            params.append(pytest.param(doc["machine"], case, id=f"{fname}::{case['name']}"))
    return params


def test_every_trace_file_is_replayed() -> None:
    vendored = {p.name for p in TRACES_DIR.glob("*.json")} - {"schema.json"}
    assert vendored == set(TRACE_FILES)
    assert (TRACES_DIR / "PINNED_COMMIT").read_text().strip()


def test_vendor_script_lists_the_replayed_traces() -> None:
    """The vendor script copies exactly the trace files this replay covers."""
    script = (Path(__file__).parents[2] / "scripts" / "vendor-contract-traces.sh").read_text()
    body = script.split("TRACES=(", 1)[1].split(")", 1)[0]
    assert tuple(body.split()) == TRACE_FILES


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
