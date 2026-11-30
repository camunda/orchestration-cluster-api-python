"""Job-command retry with lease-token fencing and the unfenced switch (issue #501).

| command          | lease token present        | no lease token                         |
| complete_job     | retry not-applied, unknown | retry not-applied, unknown             |
| fail_job         | retry not-applied, unknown | retry not-applied; unknown per switch  |
| throw_job_error  | retry not-applied, unknown | same as fail_job                       |

Every test is parametrized over all three commands where the rule applies to them, so the
whole command class is guarded, not one instance.
"""

from __future__ import annotations

import json
from typing import Any, Callable
from unittest.mock import MagicMock

import httpx
import pytest

from camunda_orchestration_sdk import CamundaAsyncClient
from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.configuration_resolver import (
    ConfigurationResolver,
    read_environment,
)
from camunda_orchestration_sdk.runtime.job_worker import (
    JobError,
    JobFailure,
    JobWorker,
    UnfencedFailAndErrorRetry,
    WorkerConfig,
    resolve_worker_config,
)

_START_S = 1_000_000.0
_DEADLINE_MS = int((_START_S + 60) * 1000)


def _complete(job: Any) -> dict[str, Any]:
    return {"ok": True}


def _fail(job: Any) -> Any:
    raise JobFailure("nope", retries=1)


def _error(job: Any) -> Any:
    raise JobError("E1", "bpmn error")


_COMMANDS: dict[str, tuple[Callable[[Any], Any], str]] = {
    "complete": (_complete, "/completion"),
    "fail": (_fail, "/failure"),
    "error": (_error, "/error"),
}


def _job(token: str | None = None, deadline_ms: int = _DEADLINE_MS) -> MagicMock:
    job = MagicMock(spec=ActivatedJobResult)
    job.job_key = "12345"
    job.retries = 3
    job.job_lease_token = token
    job.deadline = deadline_ms
    return job


def _problem(code: int) -> httpx.Response:
    return httpx.Response(
        code,
        json={
            "type": "about:blank",
            "title": "x",
            "status": code,
            "detail": "x",
            "instance": "/",
        },
    )


class _Recorder:
    def __init__(self, suffix: str, responder: Callable[[int], httpx.Response]):
        self.suffix = suffix
        self.responder = responder
        self.command_requests = 0
        self.paths: list[str] = []
        self.bodies: list[dict[str, Any]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.paths.append(request.url.path)
        if request.url.path.endswith(self.suffix):
            self.command_requests += 1
            self.bodies.append(json.loads(request.content or b"{}"))
            return self.responder(self.command_requests)
        return httpx.Response(204)

    def fail_calls(self) -> int:
        return len([p for p in self.paths if p.endswith("/failure")])


def _worker(
    recorder: _Recorder,
    callback: Callable[[Any], Any],
    clock: ManualClock | None = None,
    **config: Any,
) -> JobWorker:
    client = CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(recorder)})
    worker = JobWorker(
        client,
        callback,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000, **config),
        clock=clock or ManualClock(start=_START_S),
    )
    worker._job_command_backoff_base_s = 1.0  # pyright: ignore[reportPrivateUsage]
    worker._job_command_backoff_max_s = 1.0  # pyright: ignore[reportPrivateUsage]
    return worker


def _unknown_then(
    final: Callable[[int], httpx.Response],
) -> Callable[[int], httpx.Response]:
    return lambda n: _problem(504) if n == 1 else final(n)


_OK: Callable[[int], httpx.Response] = lambda _n: httpx.Response(204)  # noqa: E731


@pytest.mark.asyncio
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_complete_unknown_outcome_is_retried_with_and_without_token(
    token: str | None,
) -> None:
    recorder = _Recorder("/completion", _unknown_then(_OK))
    worker = _worker(recorder, _complete)

    await worker._execute_job(_job(token))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 2
    assert recorder.fail_calls() == 0
    if token is not None:
        assert all(b.get("jobLeaseToken") == token for b in recorder.bodies)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
async def test_fenced_command_unknown_outcome_is_retried(command: str) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _unknown_then(_OK))
    worker = _worker(recorder, callback)

    await worker._execute_job(_job("lease-1"))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 2
    assert all(b.get("jobLeaseToken") == "lease-1" for b in recorder.bodies)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_404_on_retry_counts_as_done(
    command: str, token: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    callback, suffix = _COMMANDS[command]
    # not-applied first so every command (fenced or not) retries, then 404.
    recorder = _Recorder(suffix, lambda n: _problem(503) if n == 1 else _problem(404))
    worker = _worker(recorder, callback)
    warnings: list[str] = []
    errors: list[str] = []
    monkeypatch.setattr(
        worker.logger, "warning", lambda msg, *a, **k: warnings.append(msg)
    )
    monkeypatch.setattr(worker.logger, "error", lambda msg, *a, **k: errors.append(msg))

    await worker._execute_job(_job(token))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 2
    assert recorder.fail_calls() == (2 if command == "fail" else 0)
    assert warnings == [] and errors == []


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
async def test_409_on_retry_of_leased_command_counts_as_done(
    command: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _unknown_then(lambda _n: _problem(409)))
    worker = _worker(recorder, callback)
    infos: list[str] = []
    errors: list[str] = []
    monkeypatch.setattr(worker.logger, "info", lambda msg, *a, **k: infos.append(msg))
    monkeypatch.setattr(worker.logger, "error", lambda msg, *a, **k: errors.append(msg))

    await worker._execute_job(_job("lease-1"))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 2
    assert recorder.fail_calls() == (2 if command == "fail" else 0)
    assert errors == []
    assert any("409" in m for m in infos), infos


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["fail", "error"])
@pytest.mark.parametrize("switch", [None, "off"])
async def test_unfenced_fail_unknown_outcome_not_retried_when_off(
    command: str, switch: str | None
) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _unknown_then(_OK))
    worker = _worker(
        recorder, callback, job_command_retry_unfenced_fail_and_error=switch
    )

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["fail", "error"])
async def test_within_lease_retries_unfenced_fail(command: str) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _unknown_then(_OK))
    worker = _worker(
        recorder, callback, job_command_retry_unfenced_fail_and_error="within-lease"
    )

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["fail", "error"])
@pytest.mark.parametrize("margin_ms", [None, 500])
async def test_within_lease_stops_at_deadline_minus_margin(
    command: str, margin_ms: int | None
) -> None:
    callback, suffix = _COMMANDS[command]
    clock = ManualClock(start=_START_S)
    sent_at: list[float] = []

    def responder(_n: int) -> httpx.Response:
        sent_at.append(clock.now())
        return _problem(504)

    recorder = _Recorder(suffix, responder)
    worker = _worker(
        recorder,
        callback,
        clock=clock,
        job_command_retry_unfenced_fail_and_error="within-lease",
        job_command_retry_lease_margin_ms=margin_ms,
    )
    worker._job_command_max_attempts = 1000  # pyright: ignore[reportPrivateUsage]
    deadline_ms = int((_START_S + 5) * 1000)
    margin = 2000 if margin_ms is None else margin_ms
    cutoff = (deadline_ms - margin) / 1000

    await worker._execute_job(_job(deadline_ms=deadline_ms))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests > 1
    assert all(t < cutoff for t in sent_at), (sent_at, cutoff)
    # It retried for as long as the next attempt could still land before the cutoff.
    assert sent_at[-1] + 1.0 >= cutoff


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_retries_exhausted_no_fail_job_one_warning(
    command: str, token: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, lambda _n: _problem(503))
    worker = _worker(recorder, callback)
    warnings: list[str] = []
    monkeypatch.setattr(
        worker.logger, "warning", lambda msg, *a, **k: warnings.append(msg)
    )

    await worker._execute_job(_job(token))  # pyright: ignore[reportPrivateUsage]

    attempts = worker._job_command_max_attempts  # pyright: ignore[reportPrivateUsage]
    assert recorder.command_requests == attempts
    # No fail_job beyond the command itself when the command IS fail_job.
    assert recorder.fail_calls() == (attempts if command == "fail" else 0)
    assert len(warnings) == 1
    assert f"outcome unknown after {attempts} attempts" in warnings[0]
    assert "will time out and be re-activated" in warnings[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_handler_error_still_fails_job(token: str | None) -> None:
    def boom(job: Any) -> Any:
        raise RuntimeError("handler bug")

    recorder = _Recorder("/failure", _OK)
    worker = _worker(recorder, boom)

    await worker._execute_job(_job(token))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 1
    assert recorder.bodies[0].get("errorMessage") == "handler bug"


# --- Precedence: per-worker > client config > env > default ---------------------------
def _configuration(env: dict[str, str], explicit: dict[str, Any] | None) -> Any:
    return ConfigurationResolver(read_environment(env), explicit).resolve().effective


@pytest.mark.parametrize(
    "worker_value,client_value,env_value,expected",
    [
        (None, None, None, "off"),
        (None, None, "within-lease", "within-lease"),
        (None, "off", "within-lease", "off"),
        (None, "within-lease", None, "within-lease"),
        ("off", "within-lease", "within-lease", "off"),
        ("within-lease", "off", "off", "within-lease"),
    ],
)
def test_unfenced_switch_precedence(
    worker_value: UnfencedFailAndErrorRetry | None,
    client_value: str | None,
    env_value: str | None,
    expected: str,
) -> None:
    env = {} if env_value is None else {"CAMUNDA_JOB_COMMAND_RETRY_UNFENCED": env_value}
    explicit = (
        None
        if client_value is None
        else {"CAMUNDA_JOB_COMMAND_RETRY_UNFENCED": client_value}
    )
    cfg = resolve_worker_config(
        WorkerConfig(
            job_type="t",
            job_timeout_milliseconds=1000,
            job_command_retry_unfenced_fail_and_error=worker_value,
        ),
        _configuration(env, explicit),
    )
    assert cfg.job_command_retry_unfenced_fail_and_error == expected


@pytest.mark.parametrize(
    "worker_value,client_value,env_value,expected",
    [
        (None, None, None, 2000),
        (None, None, "700", 700),
        (None, "300", "700", 300),
        (100, "300", "700", 100),
    ],
)
def test_lease_margin_precedence(
    worker_value: int | None,
    client_value: str | None,
    env_value: str | None,
    expected: int,
) -> None:
    env = (
        {}
        if env_value is None
        else {"CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS": env_value}
    )
    explicit = (
        None
        if client_value is None
        else {"CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS": client_value}
    )
    cfg = resolve_worker_config(
        WorkerConfig(
            job_type="t",
            job_timeout_milliseconds=1000,
            job_command_retry_lease_margin_ms=worker_value,
        ),
        _configuration(env, explicit),
    )
    assert cfg.job_command_retry_lease_margin_ms == expected


def test_invalid_switch_value_is_rejected() -> None:
    from pydantic import ValidationError

    with pytest.raises((ValidationError, ValueError)):
        _configuration({"CAMUNDA_JOB_COMMAND_RETRY_UNFENCED": "always"}, None)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["fail", "error"])
async def test_within_lease_uncertainty_persists_across_not_applied_responses(
    command: str,
) -> None:
    """504 then 503s: the first outcome stays unknown, so the cutoff still bounds retries."""
    callback, suffix = _COMMANDS[command]
    clock = ManualClock(start=_START_S)
    sent_at: list[float] = []

    def responder(n: int) -> httpx.Response:
        sent_at.append(clock.now())
        return _problem(504 if n == 1 else 503)

    recorder = _Recorder(suffix, responder)
    worker = _worker(
        recorder,
        callback,
        clock=clock,
        job_command_retry_unfenced_fail_and_error="within-lease",
    )
    worker._job_command_max_attempts = 1000  # pyright: ignore[reportPrivateUsage]
    deadline_ms = int((_START_S + 5) * 1000)
    cutoff = (deadline_ms - 2000) / 1000

    await worker._execute_job(_job(deadline_ms=deadline_ms))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests > 1
    assert all(t < cutoff for t in sent_at), (sent_at, cutoff)
    assert recorder.fail_calls() == (recorder.command_requests if command == "fail" else 0)


class _OversleepingClock(ManualClock):
    """A clock whose backoff sleeps overrun, as a delayed wake-up would."""

    async def sleep(self, seconds: float) -> None:
        await super().sleep(seconds + 10.0)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", ["fail", "error"])
async def test_within_lease_rechecks_cutoff_after_backoff(command: str) -> None:
    callback, suffix = _COMMANDS[command]
    clock = _OversleepingClock(start=_START_S)
    sent_at: list[float] = []

    def responder(_n: int) -> httpx.Response:
        sent_at.append(clock.now())
        return _problem(504)

    recorder = _Recorder(suffix, responder)
    worker = _worker(
        recorder,
        callback,
        clock=clock,
        job_command_retry_unfenced_fail_and_error="within-lease",
    )
    deadline_ms = int((_START_S + 5) * 1000)

    await worker._execute_job(_job(deadline_ms=deadline_ms))  # pyright: ignore[reportPrivateUsage]

    # The wake-up landed past deadline - margin, so no retry went out.
    assert sent_at == [_START_S]


# --- Review round 5: retries bounded by the lease deadline; captured-client errors -------


# --- Review round 6: the deadline gate is scoped to unfenced fail/error after unknown ------


def _gated(command: str, token: str | None, first: int) -> bool:
    return command != "complete" and token is None and first == 504


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("token", [None, "lease-1"])
@pytest.mark.parametrize("first", [503, 504])
async def test_deadline_gate_applies_only_to_unfenced_fail_and_error_after_unknown(
    command: str, token: str | None, first: int
) -> None:
    """Issue #501: under "within-lease" only an unfenced fail / throw-error retried after an
    unknown outcome stops at deadline - margin; every other retry keeps the attempt budget,
    even with a deadline already inside the margin."""
    callback, suffix = _COMMANDS[command]
    clock = ManualClock(start=_START_S)
    sent_at: list[float] = []

    def responder(_n: int) -> httpx.Response:
        sent_at.append(clock.now())
        return _problem(first)

    recorder = _Recorder(suffix, responder)
    worker = _worker(
        recorder,
        callback,
        clock=clock,
        job_command_retry_unfenced_fail_and_error="within-lease",
    )
    worker._job_command_max_attempts = 4  # pyright: ignore[reportPrivateUsage]
    # Deadline already inside the margin (e.g. a 1 s activation timeout, 2 s margin).
    deadline_ms = int((_START_S + 1) * 1000)

    await worker._execute_job(_job(token, deadline_ms=deadline_ms))  # pyright: ignore[reportPrivateUsage]

    if _gated(command, token, first):
        assert recorder.command_requests == 1
    else:
        assert recorder.command_requests == 4
    # No fail_job beyond the command itself.
    assert recorder.fail_calls() == (recorder.command_requests if command == "fail" else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_off_keeps_attempt_budget_for_not_applied(command: str, token: str | None) -> None:
    """With the switch "off", a not-applied retry is not cut short by the deadline."""
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, lambda _n: _problem(503))
    worker = _worker(recorder, callback, clock=ManualClock(start=_START_S))
    worker._job_command_max_attempts = 3  # pyright: ignore[reportPrivateUsage]

    await worker._execute_job(_job(token, deadline_ms=int((_START_S + 1) * 1000)))  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 3


def _captured_client_handler(path: str) -> Callable[[Any], Any]:
    """A handler that sends a terminal command through a client it captured (not
    job.client), then lets that command's error propagate."""
    client = CamundaAsyncClient(
        httpx_args={"transport": httpx.MockTransport(lambda _r: _problem(504))}
    )
    method = {"/completion": "complete_job", "/failure": "fail_job", "/error": "throw_job_error"}[path]
    from camunda_orchestration_sdk.models.job_completion_request import JobCompletionRequest
    from camunda_orchestration_sdk.models.job_error_request import JobErrorRequest
    from camunda_orchestration_sdk.models.job_fail_request import JobFailRequest

    data = {
        "complete_job": JobCompletionRequest(),
        "fail_job": JobFailRequest(retries=0),
        "throw_job_error": JobErrorRequest(error_code="E"),
    }[method]

    async def handler(job: Any) -> Any:
        await getattr(client, method)(job_key=job.job_key, data=data)

    return handler


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/completion", "/failure", "/error"])
async def test_captured_client_command_error_does_not_fail_same_job(
    path: str,
) -> None:
    recorder = _Recorder("/failure", _OK)
    worker = _worker(recorder, _captured_client_handler(path))

    await worker._execute_job(_job("lease-1"))  # pyright: ignore[reportPrivateUsage]

    # The worker's own client sent nothing: no fail_job after the handler's command.
    assert recorder.paths == []


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/v2/jobs/12345/completion", True),
        ("/v2/jobs/12345/failure", True),
        ("/v2/jobs/12345/error", True),
        ("/v2/jobs/999/completion", False),
        ("/v2/jobs/search", False),
    ],
)
def test_transport_error_from_terminal_command_is_detected(path: str, expected: bool) -> None:
    from camunda_orchestration_sdk.runtime.job_worker import (
        _terminal_job_command_error,  # pyright: ignore[reportPrivateUsage]
    )

    request = httpx.Request("POST", f"http://x{path}")
    exc = httpx.ReadTimeout("t", request=request)
    wrapped = RuntimeError("handler")
    wrapped.__cause__ = exc
    assert _terminal_job_command_error(exc, "12345") is expected
    assert _terminal_job_command_error(wrapped, "12345") is expected
    # A connect failure was never sent: an ordinary handler error.
    refused = httpx.ConnectError("refused", request=request)
    assert _terminal_job_command_error(refused, "12345") is False


@pytest.mark.asyncio
async def test_unrelated_handler_error_still_fails_job() -> None:
    def boom(job: Any) -> Any:
        raise ValueError("bad input")

    recorder = _Recorder("/failure", _OK)
    worker = _worker(recorder, boom)
    await worker._execute_job(_job("lease-1"))  # pyright: ignore[reportPrivateUsage]
    assert recorder.fail_calls() == 1


@pytest.mark.asyncio
async def test_captured_client_definite_rejection_still_fails_job() -> None:
    """A captured client's command that was definitely rejected (400) did not land, so the
    handler's error is an ordinary failure answered with fail_job."""
    client = CamundaAsyncClient(
        httpx_args={"transport": httpx.MockTransport(lambda _r: _problem(400))}
    )

    async def handler(job: Any) -> Any:
        await client.complete_job(job_key=job.job_key)

    recorder = _Recorder("/failure", _OK)
    worker = _worker(recorder, handler)
    await worker._execute_job(_job("lease-1"))  # pyright: ignore[reportPrivateUsage]
    assert recorder.fail_calls() == 1


# --- Review round 6: command errors match the operation AND the target job ---------------


@pytest.mark.asyncio
@pytest.mark.parametrize("path", ["/completion", "/failure", "/error"])
@pytest.mark.parametrize("status", [404, 504])
async def test_captured_client_command_for_other_job_still_fails_job(
    path: str, status: int
) -> None:
    """A handler for job A whose command for job B fails takes the normal failure path."""
    client = CamundaAsyncClient(
        httpx_args={"transport": httpx.MockTransport(lambda _r: _problem(status))}
    )
    method = {"/completion": "complete_job", "/failure": "fail_job", "/error": "throw_job_error"}[path]
    from camunda_orchestration_sdk.models.job_completion_request import JobCompletionRequest
    from camunda_orchestration_sdk.models.job_error_request import JobErrorRequest
    from camunda_orchestration_sdk.models.job_fail_request import JobFailRequest

    data = {
        "complete_job": JobCompletionRequest(),
        "fail_job": JobFailRequest(retries=0),
        "throw_job_error": JobErrorRequest(error_code="E"),
    }[method]

    async def handler(_job: Any) -> Any:
        await getattr(client, method)(job_key="99999", data=data)

    recorder = _Recorder("/failure", _OK)
    worker = _worker(recorder, handler)
    await worker._execute_job(_job("lease-1"))  # pyright: ignore[reportPrivateUsage]
    assert recorder.fail_calls() == 1


@pytest.mark.parametrize("key,expected", [("12345", True), ("99999", False)])
def test_job_command_error_matches_target_job(key: str, expected: bool) -> None:
    from camunda_orchestration_sdk.runtime.job_worker import (
        JobCommandOutcomeUnknown,
        _terminal_job_command_error,  # pyright: ignore[reportPrivateUsage]
    )

    err = JobCommandOutcomeUnknown("complete_job", key, RuntimeError("504"))
    wrapped = RuntimeError("handler")
    wrapped.__cause__ = err
    assert _terminal_job_command_error(err, "12345") is expected
    assert _terminal_job_command_error(wrapped, "12345") is expected


def test_api_error_without_job_key_is_a_handler_error() -> None:
    from camunda_orchestration_sdk.errors import UnexpectedStatus
    from camunda_orchestration_sdk.runtime.job_worker import (
        _terminal_job_command_error,  # pyright: ignore[reportPrivateUsage]
    )

    assert _terminal_job_command_error(
        UnexpectedStatus(504, b"", operation_id="complete_job"), "12345"
    ) is False
    assert _terminal_job_command_error(
        UnexpectedStatus(504, b"", operation_id="complete_job", job_key="12345"), "12345"
    ) is True


def _all_job_key_operations() -> list[tuple[str, str]]:
    """Every generated API wrapper taking a job_key (the class of job-targeting operations)."""
    import importlib
    import inspect
    import pkgutil

    import camunda_orchestration_sdk.api as api_pkg

    found: list[tuple[str, str]] = []
    for mod in pkgutil.walk_packages(api_pkg.__path__, api_pkg.__name__ + "."):
        if mod.ispkg:
            continue
        module = importlib.import_module(mod.name)
        fn = getattr(module, "sync", None)
        if fn is not None and "job_key" in inspect.signature(fn).parameters:
            found.append((mod.name, mod.name.rsplit(".", 1)[1]))
    return found


_JOB_KEY_OPS = _all_job_key_operations()


def test_job_key_operations_discovered() -> None:
    names = {op for _, op in _JOB_KEY_OPS}
    assert {"complete_job", "fail_job", "throw_job_error"} <= names


@pytest.mark.parametrize("raise_on_unexpected", [True, False])
@pytest.mark.parametrize("module_name,op", _JOB_KEY_OPS)
@pytest.mark.asyncio
async def test_unexpected_status_carries_operation_and_job_key(
    module_name: str, op: str, raise_on_unexpected: bool
) -> None:
    """An undocumented status (e.g. 504) must carry operation_id and job_key on both the
    raise_on_unexpected_status paths, sync and async, so the worker never mistakes an
    unknown-outcome command for its own job for a handler failure."""
    import importlib
    import inspect

    from camunda_orchestration_sdk.client import AuthenticatedClient
    from camunda_orchestration_sdk.errors import UnexpectedStatus

    module = importlib.import_module(module_name)
    transport = httpx.MockTransport(lambda _req: httpx.Response(504, content=b"gw"))
    for variant in ("sync", "asyncio"):
        client = AuthenticatedClient(
            base_url="http://test",
            token="t",
            raise_on_unexpected_status=raise_on_unexpected,
        )
        if variant == "sync":
            client.set_httpx_client(httpx.Client(base_url="http://test", transport=transport))
        else:
            client.set_async_httpx_client(
                httpx.AsyncClient(base_url="http://test", transport=transport)
            )
        fn = getattr(module, variant)
        kwargs: dict[str, Any] = {"job_key": "12345", "client": client}
        params = inspect.signature(fn).parameters
        if "body" in params and params["body"].default is inspect.Parameter.empty:
            kwargs["body"] = MagicMock(to_dict=lambda: {})
        with pytest.raises(UnexpectedStatus) as info:
            result = fn(**kwargs)
            if variant == "asyncio":
                await result
        assert info.value.operation_id == op
        assert info.value.job_key == "12345"
