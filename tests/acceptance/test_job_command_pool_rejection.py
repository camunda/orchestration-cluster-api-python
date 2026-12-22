"""A job command the transport pool rejects locally is retried until the lease deadline.

Ada contract ``Pool_Rejection_Step`` (decision ``transport.pool-rejected-command``, issue
#701): a terminal job command (complete / fail / throw error) that the pool rejected was
never sent, so it is retried with the contract backoff while the retry would be sent before
the job's deadline, then reported as exhausted. A user's ordinary request keeps fail-fast
semantics (see ``test_pool_admission_throughput``).

Every test runs over all three commands and with and without a lease token, so the whole
terminal-command class is guarded.
"""

from __future__ import annotations

from typing import Any, Callable

import httpx
import pytest

from unittest.mock import MagicMock

from camunda_orchestration_sdk import CamundaAsyncClient
from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.job_worker import (
    JobCommandRetriesExhausted,
    JobError,
    JobFailure,
    JobWorker,
    WorkerConfig,
)
from camunda_orchestration_sdk.runtime.pool_admission import PoolOverflowError

_START_S = 1_000_000.0
_BASE_S = 0.1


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


def _job(token: str | None, deadline_ms: int) -> MagicMock:
    job = MagicMock(spec=ActivatedJobResult)
    job.job_key = "12345"
    job.retries = 3
    job.job_lease_token = token
    job.deadline = deadline_ms
    return job


class _FullPool:
    """Rejects the first ``rejections`` sends of the command locally, as a full pool does."""

    def __init__(self, suffix: str, rejections: int) -> None:
        self.suffix = suffix
        self.rejections = rejections
        self.rejected = 0
        self.sent: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith(self.suffix) and self.rejected < self.rejections:
            self.rejected += 1
            raise PoolOverflowError("HTTP pool full")
        self.sent.append(path)
        return httpx.Response(204)

    def commands_sent(self, suffix: str) -> int:
        return len([p for p in self.sent if p.endswith(suffix)])


def _worker(pool: _FullPool, callback: Callable[[Any], Any], clock: ManualClock) -> JobWorker:
    client = CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(pool)})
    worker = JobWorker(
        client,
        callback,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000),
        clock=clock,
    )
    worker._job_command_backoff_base_s = _BASE_S  # pyright: ignore[reportPrivateUsage]
    worker._job_command_backoff_max_s = 2.0  # pyright: ignore[reportPrivateUsage]
    return worker


def _capture(worker: JobWorker, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Warnings about a command the full pool kept rejecting."""
    warnings: list[str] = []

    def warn(msg: str, *a: Any, **k: Any) -> None:
        if "full HTTP pool" in msg:
            warnings.append(msg)

    monkeypatch.setattr(worker.logger, "warning", warn)
    return warnings


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_rejected_command_is_retried_then_sent(
    command: str, token: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Trace ``job-command-rejected-then-admitted``: the pool frees up, the command lands."""
    callback, suffix = _COMMANDS[command]
    pool = _FullPool(suffix, rejections=2)
    clock = ManualClock(start=_START_S)
    worker = _worker(pool, callback, clock)
    errors = _capture(worker, monkeypatch)

    await worker._execute_job(_job(token, int((_START_S + 10) * 1000)))  # pyright: ignore[reportPrivateUsage]

    assert pool.rejected == 2
    assert pool.commands_sent(suffix) == 1
    assert errors == []
    # Never answered with fail_job: the handler's command is what gets sent.
    assert pool.commands_sent("/failure") == (1 if command == "fail" else 0)


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("token", [None, "lease-1"])
async def test_rejected_command_stops_before_the_lease_deadline(
    command: str, token: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Trace ``job-command-rejected-until-deadline``: no retry is sent at or past the
    deadline; the failure is reported as exhausted."""
    callback, suffix = _COMMANDS[command]
    pool = _FullPool(suffix, rejections=1_000)
    clock = ManualClock(start=_START_S)
    deadline_s = _START_S + 1.0
    worker = _worker(pool, callback, clock)
    errors = _capture(worker, monkeypatch)
    raised: list[BaseException] = []
    original = worker._send_job_command  # pyright: ignore[reportPrivateUsage]

    async def spy(*a: Any, **k: Any) -> object:
        try:
            return await original(*a, **k)
        except BaseException as exc:
            raised.append(exc)
            raise

    monkeypatch.setattr(worker, "_send_job_command", spy)

    await worker._execute_job(_job(token, int(deadline_s * 1000)))  # pyright: ignore[reportPrivateUsage]

    assert pool.rejected > 1, "a rejected job command must be retried"
    assert clock.now() < deadline_s
    assert pool.commands_sent(suffix) == 0
    assert pool.commands_sent("/failure") == 0
    assert len(raised) == 1 and isinstance(raised[0], JobCommandRetriesExhausted)
    assert len(errors) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
async def test_rejected_command_past_its_deadline_is_not_retried(
    command: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A deadline at or before now never retries."""
    callback, suffix = _COMMANDS[command]
    pool = _FullPool(suffix, rejections=1_000)
    clock = ManualClock(start=_START_S)
    worker = _worker(pool, callback, clock)
    errors = _capture(worker, monkeypatch)

    await worker._execute_job(_job(None, int(_START_S * 1000)))  # pyright: ignore[reportPrivateUsage]

    assert pool.rejected == 1
    assert len(errors) == 1


_RUN_COMMANDS = ["complete_job", "fail_job", "throw_job_error"]


@pytest.mark.parametrize("command", _RUN_COMMANDS)
@pytest.mark.parametrize("token", [None, "lease-1"])
def test_pool_retry_after_delayed_wakeup_is_not_sent_past_deadline(
    command: str, token: str | None
) -> None:
    """A backoff sleep that overruns the job deadline must not send the retry (#701)."""
    clock = ManualClock(start=_START_S)
    worker = _worker(_FullPool("/x", 0), _complete, clock)
    deadline_s = _START_S + 1.0
    run = worker._job_command_run(command, "1", token, int(deadline_s * 1000))  # pyright: ignore[reportPrivateUsage]
    run.before_send()
    delay = run.after_error(PoolOverflowError("HTTP pool full"))
    assert delay is not None
    clock.sleep_sync(2.0)  # delayed wake-up, past the deadline
    with pytest.raises(JobCommandRetriesExhausted):
        run.before_send()


@pytest.mark.parametrize("command", _RUN_COMMANDS)
@pytest.mark.parametrize("token", [None, "lease-1"])
def test_pool_retry_admission_is_bounded_by_deadline(
    command: str, token: str | None
) -> None:
    """A queued pool admission for the retry must not outlive the job deadline (#701)."""
    clock = ManualClock(start=_START_S)
    worker = _worker(_FullPool("/x", 0), _complete, clock)
    deadline_s = _START_S + 1.0
    run = worker._job_command_run(command, "1", token, int(deadline_s * 1000))  # pyright: ignore[reportPrivateUsage]
    run.before_send()
    run.after_error(PoolOverflowError("HTTP pool full"))
    run.before_send()
    budget = run.admission_budget_s()
    assert budget is not None
    assert budget <= deadline_s - clock.now()
