"""Job command retry policy (issue #498).

The worker retries job commands when the server says the command was NOT applied
(429 / 503 / connect failure before send). After an unknown outcome (500 / 502 / 504, read
timeout, reset after send) only complete_job and fenced commands are retried (issue #501;
see test_job_command_retry_lease.py), and the worker sends no follow-up ``fail_job``. A 404 is logged as
"job not found" without a follow-up ``fail_job`` either.

These run the worker against a real ``CamundaAsyncClient`` on an ``httpx.MockTransport`` so
the whole path (generated error mapping included) is covered for every job command.
"""

from __future__ import annotations

from typing import Any, Callable
from unittest.mock import MagicMock

import httpx
import pytest

from camunda_orchestration_sdk import CamundaAsyncClient
from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.runtime.job_worker import (
    JobError,
    JobFailure,
    JobWorker,
    WorkerConfig,
    classify_job_command_error,
)

def _complete(job: Any) -> dict[str, Any]:
    return {"ok": True}


def _fail(job: Any) -> Any:
    raise JobFailure("nope", retries=1)


def _error(job: Any) -> Any:
    raise JobError("E1", "bpmn error")


# command -> (handler that triggers it, URL suffix it posts to)
_COMMANDS: dict[str, tuple[Callable[[Any], Any], str]] = {
    "complete": (_complete, "/completion"),
    "fail": (_fail, "/failure"),
    "error": (_error, "/error"),
}


def _job() -> MagicMock:
    job = MagicMock(spec=ActivatedJobResult)
    job.job_key = "12345"
    job.retries = 3
    job.job_lease_token = None
    return job


class _Recorder:
    def __init__(self, command_suffix: str, responder: Callable[[int], httpx.Response]):
        self.suffix = command_suffix
        self.responder = responder
        self.command_requests = 0
        self.paths: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.paths.append(request.url.path)
        if request.url.path.endswith(self.suffix):
            self.command_requests += 1
            return self.responder(self.command_requests)
        return httpx.Response(204)


def _worker(recorder: _Recorder, callback: Callable[[Any], Any]) -> JobWorker:
    client = CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(recorder)})
    worker = JobWorker(
        client, callback, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    worker._job_command_backoff_base_s = 0.001  # pyright: ignore[reportPrivateUsage]
    worker._job_command_backoff_max_s = 0.001  # pyright: ignore[reportPrivateUsage]
    return worker


def _status(code: int) -> Callable[[int], httpx.Response]:
    return lambda _n: httpx.Response(
        code, json={"type": "about:blank", "title": "x", "status": code, "detail": "x", "instance": "/"}
    )


def _raise(exc: Exception) -> Callable[[int], httpx.Response]:
    def responder(_n: int) -> httpx.Response:
        raise exc

    return responder


_UNKNOWN_OUTCOMES: dict[str, Callable[[int], httpx.Response]] = {
    "504": _status(504),
    "502": _status(502),
    "500": _status(500),
    "read-timeout": _raise(httpx.ReadTimeout("read timed out")),
    "reset-after-send": _raise(httpx.RemoteProtocolError("connection reset")),
    "read-error": _raise(httpx.ReadError("connection reset by peer")),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("outcome", sorted(_UNKNOWN_OUTCOMES))
async def test_unknown_outcome_sends_no_follow_up_fail(
    command: str, outcome: str
) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _UNKNOWN_OUTCOMES[outcome])
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    # complete_job is always retried after an unknown outcome (issue #501); unfenced
    # fail / throw-error are not, under the default "off" switch.
    expected = worker._job_command_max_attempts if command == "complete" else 1  # pyright: ignore[reportPrivateUsage]
    assert recorder.command_requests == expected
    # No follow-up fail_job (other than the command itself when it IS fail_job).
    fail_calls = [p for p in recorder.paths if p.endswith("/failure")]
    assert len(fail_calls) == (1 if command == "fail" else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("code", [429, 503, "500-resource-exhausted"])
async def test_not_applied_status_is_retried(command: str, code: int | str) -> None:
    callback, suffix = _COMMANDS[command]

    def rejected(_n: int) -> httpx.Response:
        if code == "500-resource-exhausted":
            return httpx.Response(
                500,
                json={"type": "about:blank", "title": "RESOURCE_EXHAUSTED", "status": 500,
                      "detail": "RESOURCE_EXHAUSTED", "instance": "/"},
            )
        assert isinstance(code, int)
        return _status(code)(_n)

    def responder(n: int) -> httpx.Response:
        return rejected(n) if n < 3 else httpx.Response(204)

    recorder = _Recorder(suffix, responder)
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 3
    fail_calls = [p for p in recorder.paths if p.endswith("/failure")]
    assert len(fail_calls) == (3 if command == "fail" else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
async def test_connect_failure_before_send_is_retried(command: str) -> None:
    callback, suffix = _COMMANDS[command]

    def responder(n: int) -> httpx.Response:
        if n < 2:
            raise httpx.ConnectError("connection refused")
        return httpx.Response(204)

    recorder = _Recorder(suffix, responder)
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
async def test_not_found_is_not_retried_and_sends_no_follow_up_fail(command: str) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _status(404))
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 1
    fail_calls = [p for p in recorder.paths if p.endswith("/failure")]
    assert len(fail_calls) == (1 if command == "fail" else 0)


@pytest.mark.parametrize(
    "exc,expected",
    [
        (httpx.ConnectError("x"), "retry"),
        (httpx.ConnectTimeout("x"), "retry"),
        (httpx.ReadTimeout("x"), "unknown"),
        (httpx.WriteTimeout("x"), "unknown"),
        (httpx.RemoteProtocolError("x"), "unknown"),
        (RuntimeError("x"), "other"),
    ],
)
def test_classify_transport_errors(exc: Exception, expected: str) -> None:
    assert classify_job_command_error(exc) == expected


# --- Undecodable error bodies keep their HTTP status (all three commands) ---------------
_BAD_BODIES: dict[str, Callable[[int], httpx.Response]] = {
    "empty": lambda code: httpx.Response(code, content=b""),
    "html": lambda code: httpx.Response(
        code, content=b"<html>bad gateway</html>", headers={"content-type": "text/html"}
    ),
    "incomplete-json": lambda code: httpx.Response(code, json={"unexpected": 1}),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("body", sorted(_BAD_BODIES))
@pytest.mark.parametrize("code", [404, 500])
async def test_undecodable_error_body_sends_no_follow_up_fail(
    command: str, body: str, code: int
) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, lambda _n: _BAD_BODIES[body](code))
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    # 500 is an unknown outcome: complete_job retries it (issue #501), others do not.
    retried = code == 500 and command == "complete"
    expected = worker._job_command_max_attempts if retried else 1  # pyright: ignore[reportPrivateUsage]
    assert recorder.command_requests == expected
    fail_calls = [p for p in recorder.paths if p.endswith("/failure")]
    assert len(fail_calls) == (1 if command == "fail" else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("body", sorted(_BAD_BODIES))
async def test_undecodable_503_body_is_retried(command: str, body: str) -> None:
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(
        suffix, lambda n: _BAD_BODIES[body](503) if n < 3 else httpx.Response(204)
    )
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 3


def test_every_generated_error_decode_is_tolerant() -> None:
    """Class guard: no generated endpoint decodes a 4xx/5xx body outside a try block."""
    import re
    from pathlib import Path

    import camunda_orchestration_sdk

    api = Path(camunda_orchestration_sdk.__file__).parent / "api"
    strict = re.compile(
        r"if response\.status_code == [45]\d\d:\n[ ]+response_\d+ = [^\n]*response\.json\(\)"
    )
    offenders = [str(p) for p in api.rglob("*.py") if strict.search(p.read_text())]
    assert offenders == []


# --- Handler-issued commands with unknown / not-found outcome --------------------------
def _handler_issues(command: str, swallow: bool, sync: bool) -> Callable[[Any], Any]:
    def call(job: Any) -> Any:
        if command == "complete":
            return job.client.complete_job(job_key=job.job_key)
        if command == "fail":
            from camunda_orchestration_sdk.models.job_fail_request import JobFailRequest

            return job.client.fail_job(job_key=job.job_key, data=JobFailRequest(retries=0))
        from camunda_orchestration_sdk.models.job_error_request import JobErrorRequest

        return job.client.throw_job_error(
            job_key=job.job_key, data=JobErrorRequest(error_code="E")
        )

    if sync:

        def sync_handler(job: Any) -> Any:
            try:
                call(job)
            except Exception:
                if not swallow:
                    raise
            return {"x": 1}

        return sync_handler

    async def async_handler(job: Any) -> Any:
        try:
            await call(job)
        except Exception:
            if not swallow:
                raise
        return {"x": 1}

    return async_handler


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize(
    "outcome",
    ["500", "504", "404", "400", "409", "read-timeout", "remote-protocol", "connect-error"],
)
@pytest.mark.parametrize("swallow", [True, False])
async def test_handler_command_with_uncertain_outcome_suppresses_auto_action(
    strategy: str, command: str, outcome: str, swallow: bool
) -> None:
    responders: dict[str, Callable[[int], httpx.Response]] = {
        "500": _status(500),
        "504": _status(504),
        "404": _status(404),
        # Definite rejections (ApiError) of a command that was sent: the handler owned
        # the terminal outcome, so the worker must not follow up with an automatic fail.
        "400": _status(400),
        "409": _status(409),
        "read-timeout": _raise(httpx.ReadTimeout("read timed out")),
        "remote-protocol": _raise(httpx.RemoteProtocolError("reset")),
        "connect-error": _raise(httpx.ConnectError("refused")),
    }
    _, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, responders[outcome])
    sent: list[str] = []

    def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        return recorder(request)

    handler = _handler_issues(command, swallow, sync=strategy == "thread")
    client = CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(transport)})
    worker = JobWorker(
        client,
        handler,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000),
        execution_strategy="thread" if strategy == "thread" else "async",
    )
    if strategy == "thread":
        from camunda_orchestration_sdk import CamundaClient

        worker._sync_client = CamundaClient(  # pyright: ignore[reportPrivateUsage]
            httpx_args={"transport": httpx.MockTransport(transport)}
        )

    worker._job_command_backoff_base_s = 0.001  # pyright: ignore[reportPrivateUsage]
    worker._job_command_backoff_max_s = 0.001  # pyright: ignore[reportPrivateUsage]

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    # Only the handler's own command went out: no auto-complete, no auto/fallback fail. The
    # handler's command follows the worker's retry rule (issue #501): an unknown-outcome
    # complete is retried until the budget runs out; unfenced fail/error and 404 are not.
    assert all(p.endswith(suffix) for p in sent), sent
    # Definite rejections (400/409) are never retried; a provably-not-applied send
    # (connect-error) is retried for every command.
    retried = outcome == "connect-error" or (
        command == "complete" and outcome not in ("404", "400", "409")
    )
    expected = worker._job_command_max_attempts if retried else 1  # pyright: ignore[reportPrivateUsage]
    assert len(sent) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("after_cancel", ["return", "raise", "propagate"])
async def test_handler_command_cancelled_in_flight_suppresses_auto_action(
    command: str, after_cancel: str
) -> None:
    import asyncio

    _, suffix = _COMMANDS[command]
    sent: list[str] = []
    in_flight = asyncio.Event()

    async def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        if len(sent) == 1:  # only the handler's own command hangs
            in_flight.set()
            await asyncio.Event().wait()  # never answers: cancelled mid-send
        return httpx.Response(204)

    issue = _handler_issues(command, swallow=False, sync=False)

    async def handler(job: Any) -> Any:
        task = asyncio.ensure_future(issue(job))
        await in_flight.wait()  # deterministic: the command is in flight
        task.cancel()
        if after_cancel == "propagate":
            await task
        try:
            await task
        except asyncio.CancelledError:
            if after_cancel == "raise":
                raise RuntimeError("handler gave up") from None
        return {"x": 1}

    client = CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(transport)})
    worker = JobWorker(
        client, handler, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    if after_cancel == "propagate":
        with pytest.raises(asyncio.CancelledError):
            await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]
    else:
        await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert len(sent) == 1 and sent[0].endswith(suffix), sent


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("code", [400, 409])
async def test_rejected_job_command_sends_no_fail_job(command: str, code: int) -> None:
    """Issue #501: an error from the worker's own job command never becomes fail_job."""
    callback, suffix = _COMMANDS[command]
    recorder = _Recorder(suffix, _status(code))
    worker = _worker(recorder, callback)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 1
    fail_calls = [p for p in recorder.paths if p.endswith("/failure")]
    assert len(fail_calls) == (1 if command == "fail" else 0)


# --- Handler-issued commands: same retry rule, never an automatic follow-up ------------
@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("code", [400, 409, 503])
@pytest.mark.parametrize("swallow", [True, False])
async def test_handler_command_error_on_current_job_sends_no_follow_up(
    strategy: str, command: str, code: int, swallow: bool
) -> None:
    """Any error from the handler's own command for its job suppresses auto-complete/fail."""
    _, suffix = _COMMANDS[command]
    sent: list[str] = []

    def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        return _status(code)(len(sent))

    worker = _handler_worker(transport, _handler_issues(command, swallow, sync=strategy == "thread"), strategy)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert all(p.endswith(suffix) for p in sent), sent
    expected = worker._job_command_max_attempts if code == 503 else 1  # pyright: ignore[reportPrivateUsage]
    assert len(sent) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("command", sorted(_COMMANDS))
async def test_handler_command_retried_then_applied(strategy: str, command: str) -> None:
    """A scoped command for the current job retries a not-applied response like the worker."""
    _, suffix = _COMMANDS[command]
    sent: list[str] = []

    def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        return _status(503)(len(sent)) if len(sent) == 1 else httpx.Response(204)

    worker = _handler_worker(transport, _handler_issues(command, False, sync=strategy == "thread"), strategy)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert sent == [sent[0], sent[0]] and sent[0].endswith(suffix), sent


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
async def test_handler_command_for_other_job_fails_like_any_handler_error(strategy: str) -> None:
    """A command aimed at another job is not this job's command: no retry rule, and a
    raised error is an ordinary handler failure answered with fail_job."""
    sent: list[str] = []

    def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        if "/99999/" in request.url.path:
            return _status(400)(len(sent))
        return httpx.Response(204)

    if strategy == "thread":

        def handler(job: Any) -> Any:
            job.client.complete_job(job_key="99999")

    else:

        async def handler(job: Any) -> Any:
            await job.client.complete_job(job_key="99999")

    worker = _handler_worker(transport, handler, strategy)

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert len([p for p in sent if "/99999/" in p]) == 1
    assert len([p for p in sent if p.endswith("/12345/failure")]) == 1


def _handler_worker(
    transport: Callable[[httpx.Request], httpx.Response],
    handler: Callable[[Any], Any],
    strategy: str,
) -> JobWorker:
    client = CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(transport)})
    worker = JobWorker(
        client,
        handler,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000),
        execution_strategy="thread" if strategy == "thread" else "async",
    )
    if strategy == "thread":
        from camunda_orchestration_sdk import CamundaClient

        worker._sync_client = CamundaClient(  # pyright: ignore[reportPrivateUsage]
            httpx_args={"transport": httpx.MockTransport(transport)}
        )
    worker._job_command_backoff_base_s = 0.001  # pyright: ignore[reportPrivateUsage]
    worker._job_command_backoff_max_s = 0.001  # pyright: ignore[reportPrivateUsage]
    return worker


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("swallow", [True, False])
async def test_handler_command_retries_exhausted_warns_once(
    strategy: str, command: str, swallow: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exhausting the retry budget on a handler-issued command logs the exhaustion warning
    exactly once, whether the handler catches the error or lets it propagate."""
    _, suffix = _COMMANDS[command]
    sent: list[str] = []

    def transport(request: httpx.Request) -> httpx.Response:
        sent.append(request.url.path)
        return _status(503)(len(sent))

    worker = _handler_worker(
        transport, _handler_issues(command, swallow, sync=strategy == "thread"), strategy
    )
    warnings: list[str] = []
    monkeypatch.setattr(
        worker.logger, "warning", lambda msg, *a, **k: warnings.append(str(msg))
    )

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    attempts = worker._job_command_max_attempts  # pyright: ignore[reportPrivateUsage]
    assert len(sent) == attempts and all(p.endswith(suffix) for p in sent), sent
    exhausted = [w for w in warnings if f"outcome unknown after {attempts} attempts" in w]
    assert len(exhausted) == 1, warnings
    assert "will time out and be re-activated" in exhausted[0]


@pytest.mark.asyncio
@pytest.mark.parametrize("budget", [100, 150])
@pytest.mark.parametrize("code", [503, 504])
async def test_budget_at_kernel_cap_reports_exhaustion(
    budget: int, code: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A retry budget at or above the kernel's attempt cap (ATTEMPT_COUNT_LAST) is spent at
    the cap: the last giveUp is reported as exhaustion (one warning), for both a
    not-applied status and an unknown outcome, not as "not retryable at all"."""
    callback, suffix = _COMMANDS["complete"]
    recorder = _Recorder(suffix, _status(code))
    worker = _worker(recorder, callback)
    worker._job_command_max_attempts = budget  # pyright: ignore[reportPrivateUsage]
    warnings: list[str] = []
    monkeypatch.setattr(
        worker.logger, "warning", lambda msg, *a, **k: warnings.append(str(msg))
    )

    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    assert recorder.command_requests == 100
    exhausted = [w for w in warnings if "outcome unknown after 100 attempts" in w]
    assert len(exhausted) == 1, warnings
