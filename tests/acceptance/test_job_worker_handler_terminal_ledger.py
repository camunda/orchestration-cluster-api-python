"""Issue #509: the worker consults the per-activation command ledger before any automatic
terminal command. Once the handler has sent complete / fail / throwError for its own job
(applied or outcome unknown), the worker sends neither its automatic complete (handler
returns) nor its automatic fail_job (handler raises).

Parametrised over every terminal command, both handler outcomes and both connected
strategies, so the whole class of "double terminal command" defects is covered."""

from __future__ import annotations

import asyncio
from typing import Any, Literal
from unittest.mock import AsyncMock, MagicMock

import pytest

from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.runtime.job_worker import JobWorker, WorkerConfig

COMMANDS = ["complete_job", "fail_job", "throw_job_error"]
TERMINAL = set(COMMANDS)


def _job() -> MagicMock:
    job = MagicMock(spec=ActivatedJobResult)
    job.job_key = 4242
    job.type_ = "t"
    job.retries = 3
    job.deadline = 1234567890
    job.variables = None
    job.custom_headers = {}
    job.job_lease_token = None
    return job


def _client(log: list[str], *, async_: bool) -> MagicMock:
    client = MagicMock()
    for name in COMMANDS:
        def _rec(*_a: Any, _n: str = name, **_k: Any) -> None:
            log.append(_n)
        setattr(client, name, AsyncMock(side_effect=_rec) if async_ else MagicMock(side_effect=_rec))
    return client


def _call(job: Any, command: str) -> Any:
    if command == "complete_job":
        return job.client.complete_job(job.job_key)
    if command == "fail_job":
        return job.client.fail_job(job.job_key)
    return job.client.throw_job_error(job.job_key, data=MagicMock())


async def _run(
    strategy: Literal["async", "thread"], command: str, then_raise: bool, logger: Any = None
) -> list[str]:
    log: list[str] = []
    async_client = _client(log, async_=True)

    if strategy == "async":
        async def handler(job: Any) -> None:
            await _call(job, command)
            if then_raise:
                raise RuntimeError("boom after own command")
    else:
        def handler(job: Any) -> None:  # type: ignore[misc]
            _call(job, command)
            if then_raise:
                raise RuntimeError("boom after own command")

    worker = JobWorker(
        async_client,
        handler,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000),
        logger=logger,
        execution_strategy=strategy,
    )
    if strategy == "thread":
        worker._sync_client = _client(log, async_=False)  # pyright: ignore[reportPrivateUsage]
    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]
    return log


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("command", COMMANDS)
async def test_handler_command_then_return_sends_exactly_one_command(
    strategy: Literal["async", "thread"], command: str
) -> None:
    assert await _run(strategy, command, then_raise=False) == [command]


@pytest.mark.asyncio
@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("command", COMMANDS)
async def test_handler_command_then_raise_sends_no_fail_job(
    strategy: Literal["async", "thread"], command: str
) -> None:
    assert await _run(strategy, command, then_raise=True) == [command]


@pytest.mark.asyncio
@pytest.mark.parametrize("command", COMMANDS)
async def test_in_flight_handler_command_outcome_unknown_skips_auto_command(
    command: str,
) -> None:
    """A terminal command still in flight when the handler returns has an unknown outcome:
    the ledger already records it, so no automatic complete follows."""
    log: list[str] = []
    gate = asyncio.Event()
    client = _client(log, async_=True)

    async def slow(*_a: Any, **_k: Any) -> None:
        await gate.wait()
        log.append(command)

    setattr(client, command, AsyncMock(side_effect=slow))
    tasks: list[asyncio.Task[Any]] = []

    async def handler(job: Any) -> None:
        tasks.append(asyncio.ensure_future(_call(job, command)))
        await asyncio.sleep(0)  # let the send start

    worker = JobWorker(
        client, handler, WorkerConfig(job_type="t", job_timeout_milliseconds=1000),
        execution_strategy="async",
    )
    # The timeout is a safety net only: an automatic complete would block on the gate.
    try:
        await asyncio.wait_for(
            worker._execute_job(_job()),  # pyright: ignore[reportPrivateUsage]
            timeout=5,
        )
    finally:
        gate.set()
    assert log == []  # no automatic complete while the handler's command is in flight
    await asyncio.gather(*tasks)
    assert [c for c in log if c in TERMINAL] == [command]


@pytest.mark.asyncio
async def test_skipped_auto_command_is_logged_at_debug() -> None:
    logger = MagicMock()
    logger.bind.return_value = logger
    await _run("async", "fail_job", then_raise=False, logger=logger)
    debug = [str(c.args[0]) for c in logger.debug.call_args_list]
    assert any("skipping automatic complete_job" in m for m in debug), debug
