"""Retry budget and slot release (issue #612).

* Ordinary calls retry a NOT applied failure (429, bare 503, RESOURCE_EXHAUSTED, connect
  failure) within ``CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS`` total attempts; a possibly
  applied failure (504, ...) is not retried.
* Job commands have exactly one retry layer (the worker's), bounded by the same budget.
* After a final unknown outcome the worker releases the slot once and sends no fail_job.
* Activation errors back off: base 2 s, x2 per consecutive error, cap 60 s, equal
  jitter, reset after a successful poll.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any, Callable
from unittest.mock import MagicMock

import httpx
import pytest

from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient, errors
from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.models.process_creation_by_id import ProcessCreationById
from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.configuration_resolver import (
    CamundaSdkConfigPartial,
)
from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId
from camunda_orchestration_sdk.runtime.job_worker import (
    JobError,
    JobFailure,
    JobWorker,
    WorkerConfig,
)
from camunda_orchestration_sdk.runtime.http_retry import BackpressureError
from camunda_orchestration_sdk.runtime.random_source import SeededRandom

_CLIENT_PY = (
    Path(__file__).resolve().parents[2]
    / "generated"
    / "camunda_orchestration_sdk"
    / "client.py"
)
_JOB_COMMANDS = {"complete_job", "fail_job", "throw_job_error", "complete_user_task"}

_CREATED = {
    "processDefinitionId": "p",
    "processDefinitionVersion": 1,
    "tenantId": "<default>",
    "variables": {},
    "processDefinitionKey": "1",
    "processInstanceKey": "2",
    "tags": [],
    "businessId": None,
}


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


class _Script:
    """Answers ``path_suffix`` requests from a script; the last entry repeats."""

    def __init__(self, suffix: str, script: list[int]) -> None:
        self.suffix = suffix
        self.script = script
        self.hits = 0
        self.paths: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.paths.append(request.url.path)
        if not request.url.path.endswith(self.suffix):
            return httpx.Response(204)
        code = self.script[min(self.hits, len(self.script) - 1)]
        self.hits += 1
        if code == 200:
            return httpx.Response(200, json=_CREATED)
        return _problem(code)


def _config(
    budget: int | None, retry_backpressure: bool = True
) -> CamundaSdkConfigPartial:
    # create_process_instance is an initiating call: it retries 429 / 503 only with the
    # opt-in (issue #635), so these budget tests turn it on by default.
    cfg: CamundaSdkConfigPartial = {"CAMUNDA_REST_ADDRESS": "http://api.local/v2"}
    if retry_backpressure:
        cfg["CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE"] = "true"
    if budget is not None:
        cfg["CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS"] = str(budget)
    return cfg


# --- ordinary calls -----------------------------------------------------------------


@pytest.mark.parametrize("code", [429, 503])
def test_create_retries_not_applied_within_budget_sync(code: int) -> None:
    script = _Script("/process-instances", [code, code, 200])
    client = CamundaClient(
        configuration=_config(3),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    result = client.create_process_instance(
        data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
    )
    assert str(result.process_instance_key) == "2"
    assert script.hits == 3


@pytest.mark.asyncio
async def test_create_retries_429_within_budget_async() -> None:
    script = _Script("/process-instances", [429, 429, 200])
    client = CamundaAsyncClient(
        configuration=_config(3),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    result = await client.create_process_instance(
        data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
    )
    assert str(result.process_instance_key) == "2"
    assert script.hits == 3


@pytest.mark.parametrize("budget", [1, 2, 4])
def test_ordinary_call_attempts_never_exceed_budget(budget: int) -> None:
    script = _Script("/process-instances", [429])
    client = CamundaClient(
        configuration=_config(budget),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(BackpressureError):
        client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert script.hits == budget


def test_default_budget_is_three() -> None:
    script = _Script("/process-instances", [429])
    client = CamundaClient(
        configuration=_config(None),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(BackpressureError):
        client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert script.hits == 3


@pytest.mark.parametrize("code", [500, 502, 504, 400])
def test_possibly_applied_or_rejected_call_is_not_retried(code: int) -> None:
    script = _Script("/process-instances", [code, 200])
    client = CamundaClient(
        configuration=_config(3),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert script.hits == 1


@pytest.mark.parametrize("code", [500, 502, 504])
def test_unknown_outcome_is_retried_with_opt_in_sync(code: int) -> None:
    script = _Script("/process-instances", [code, code, 200])
    cfg = _config(3)
    cfg["CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME"] = "true"
    client = CamundaClient(
        configuration=cfg,
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    result = client.create_process_instance(
        data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
    )
    assert str(result.process_instance_key) == "2"
    assert script.hits == 3


@pytest.mark.asyncio
async def test_unknown_outcome_opt_in_respects_budget_async() -> None:
    script = _Script("/process-instances", [504])
    cfg = _config(2)
    cfg["CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME"] = "true"
    client = CamundaAsyncClient(
        configuration=cfg,
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        await client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert script.hits == 2


def test_unknown_outcome_opt_in_does_not_retry_client_errors() -> None:
    script = _Script("/process-instances", [400, 200])
    cfg = _config(3)
    cfg["CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME"] = "true"
    client = CamundaClient(
        configuration=cfg,
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert script.hits == 1


def _client_methods() -> dict[str, ast.AsyncFunctionDef | ast.FunctionDef]:
    tree = ast.parse(_CLIENT_PY.read_text())
    out: dict[str, ast.AsyncFunctionDef | ast.FunctionDef] = {}
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef) and cls.name in (
            "CamundaClient",
            "CamundaAsyncClient",
        ):
            for fn in cls.body:
                if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f"{cls.name}.{fn.name}"] = fn
    return out


def _calls(fn: ast.AST) -> set[str]:
    return {
        n.func.id
        for n in ast.walk(fn)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
    }


def test_every_gated_operation_has_exactly_one_retry_layer() -> None:
    """Class guard: every operation that takes a backpressure permit retries through the
    shared helper, and job commands (retried by the worker) never do."""
    methods = _client_methods()
    gated = [
        name
        for name, fn in methods.items()
        if any(
            isinstance(n, ast.Attribute) and n.attr == "acquire" for n in ast.walk(fn)
        )
    ]
    assert gated, "expected gated operations in the generated client"
    missing = [
        n
        for n in gated
        if not ({"call_with_retry_sync", "call_with_retry_async"} & _calls(methods[n]))
    ]
    assert missing == []
    for cls in ("CamundaClient", "CamundaAsyncClient"):
        for cmd in _JOB_COMMANDS:
            fn = methods[f"{cls}.{cmd}"]
            assert not (
                {"call_with_retry_sync", "call_with_retry_async"} & _calls(fn)
            ), cmd


def test_no_operation_result_flows_back_through_the_shared_retry_helper() -> None:
    """Class guard: no generated method uses the value the shared retry helper returns.
    CodeQL merges every caller of a shared helper, so a result returned through it (for
    example list_secrets) taints every other method's result and raises false
    py/clear-text-logging-sensitive-data alerts wherever a result is printed. Each
    method keeps its result in its own list instead."""
    helpers = {"call_with_retry_sync", "call_with_retry_async"}

    def _is_helper_call(node: ast.AST | None) -> bool:
        if isinstance(node, ast.Await):
            node = node.value
        return (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in helpers
        )

    offenders: list[str] = []
    for name, fn in _client_methods().items():
        for n in ast.walk(fn):
            if isinstance(
                n, (ast.Return, ast.Assign, ast.AnnAssign)
            ) and _is_helper_call(n.value):
                offenders.append(f"{name}:{n.lineno}")
    assert offenders == []


def test_every_gated_operation_takes_a_permit_per_attempt() -> None:
    """Class guard: the backpressure permit is acquired inside the per-attempt closure
    passed to the retry helper, never in the method body around the retry loop, so a
    cap reduced mid-retry also gates the retries (and no permit is held across backoff)."""
    offenders: list[str] = []
    for name, fn in _client_methods().items():
        nested = [
            n
            for n in ast.walk(fn)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n is not fn
        ]
        inside = {id(a) for f in nested for a in ast.walk(f)}
        for n in ast.walk(fn):
            if (
                isinstance(n, ast.Attribute)
                and n.attr == "acquire"
                and id(n) not in inside
            ):
                offenders.append(name)
                break
    assert offenders == []


def test_sync_retry_takes_one_permit_per_attempt() -> None:
    """Each HTTP attempt acquires and releases its own permit (none held over backoff)."""
    script = _Script("/process-instances", [503, 503, 200])
    client = CamundaClient(
        configuration=_config(3),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    events: list[str] = []
    bp: Any = client._bp  # pyright: ignore[reportPrivateUsage]
    orig_acquire, orig_release = bp.acquire, bp.release

    def acquire() -> Any:
        events.append("acquire")
        return orig_acquire()

    def release(permit: Any) -> None:
        events.append("release")
        orig_release(permit)

    bp.acquire, bp.release = acquire, release
    client.create_process_instance(
        data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
    )
    assert script.hits == 3
    assert events == ["acquire", "release"] * 3


# --- job commands -------------------------------------------------------------------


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


def _job() -> MagicMock:
    job = MagicMock(spec=ActivatedJobResult)
    job.job_key = "12345"
    job.retries = 3
    job.job_lease_token = None
    job.deadline = None
    return job


def _worker(
    script: _Script, callback: Callable[[Any], Any], budget: int | None
) -> JobWorker:
    client = CamundaAsyncClient(
        configuration=_config(budget),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    return JobWorker(
        client, callback, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("command", sorted(_COMMANDS))
@pytest.mark.parametrize("budget", [1, 3, 4, None])
async def test_job_command_attempts_never_exceed_budget(
    command: str, budget: int | None
) -> None:
    callback, suffix = _COMMANDS[command]
    script = _Script(suffix, [503])
    worker = _worker(script, callback, budget)
    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]
    assert script.hits == (budget if budget is not None else 3)


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [503, 504])
async def test_final_outcome_releases_slot_once_without_fail_job(code: int) -> None:
    script = _Script("/completion", [code])
    worker = _worker(script, _complete, 3)
    worker.active_jobs = 1  # the slot reserved at activation
    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]
    assert script.hits == 3
    assert worker.active_jobs == 0
    assert not [p for p in script.paths if p.endswith("/failure")]


# --- activation error backoff -------------------------------------------------------


class _FixedRandom:
    def __init__(self, value: float) -> None:
        self.value = value

    def next(self) -> float:
        return self.value


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1.0, [2.0, 4.0, 8.0, 16.0, 32.0, 60.0, 60.0]),
        (0.0, [1.0, 2.0, 4.0, 8.0, 16.0, 30.0, 30.0]),
    ],
)
def test_activation_backoff_constants(value: float, expected: list[float]) -> None:
    client = CamundaAsyncClient(
        configuration=_config(None),
        random=_FixedRandom(value),
    )
    worker = JobWorker(
        client, _complete, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    got = [worker._activation_backoff_s(n) for n in range(1, 8)]  # pyright: ignore[reportPrivateUsage]
    assert got == expected


@pytest.mark.asyncio
async def test_poll_loop_backs_off_on_errors_and_resets_after_success() -> None:
    clock = ManualClock()
    client = CamundaAsyncClient(
        configuration=_config(None),
        clock=clock,
        random=_FixedRandom(1.0),
    )
    worker = JobWorker(
        client, _complete, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    outcomes: list[Exception | None] = [
        RuntimeError("1"),
        RuntimeError("2"),
        RuntimeError("3"),
        None,
        RuntimeError("4"),
    ]

    async def poll() -> list[Any]:
        if not outcomes:
            worker.running = False
            return []
        outcome = outcomes.pop(0)
        if outcome is not None:
            raise outcome
        return []

    setattr(worker, "_poll_for_jobs", poll)  # noqa: B010 — bypass the method type
    worker.running = True
    await worker.poll_loop()
    sleeps = list(clock.sleeps)
    # errors: 2, 4, 8; success: idle wait; error after the reset starts at 2 again.
    assert sleeps[:3] == [2.0, 4.0, 8.0]
    assert sleeps[3] < 1.0
    assert sleeps[4] == 2.0


class _StatusError(Exception):
    def __init__(self, status_code: int) -> None:
        super().__init__(f"HTTP {status_code}")
        self.status_code = status_code


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [401, 403])
async def test_poll_loop_uses_kernel_auth_backoff(status: int) -> None:
    clock = ManualClock()
    client = CamundaAsyncClient(
        configuration=_config(None), clock=clock, random=_FixedRandom(1.0)
    )
    worker = JobWorker(
        client, _complete, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    outcomes: list[Exception | None] = [_StatusError(status)] * 7 + [
        None,
        _StatusError(status),
        RuntimeError("transient"),
    ]

    async def poll() -> list[Any]:
        if not outcomes:
            worker.running = False
            return []
        outcome = outcomes.pop(0)
        if outcome is not None:
            raise outcome
        return []

    setattr(worker, "_poll_for_jobs", poll)  # noqa: B010 — bypass the method type
    worker.running = True
    await worker.poll_loop()
    sleeps = list(clock.sleeps)
    # Auth rejections: kernel windows from the Ada defaults (2 s, x2, cap 60 s).
    assert sleeps[:7] == [2.0, 4.0, 8.0, 16.0, 32.0, 60.0, 60.0]
    assert sleeps[7] < 1.0
    # Reset after success; auth rejections do not feed the transient error streak.
    assert sleeps[8:10] == [2.0, 2.0]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [401, 403])
async def test_transient_error_during_auth_backoff_honours_auth_window(
    status: int,
) -> None:
    # Contract trace transient-error-during-auth-backoff: a transient failure on the
    # probe must not shorten the open auth window; the next attempt waits it out.
    clock = ManualClock()
    client = CamundaAsyncClient(
        configuration=_config(None), clock=clock, random=_FixedRandom(1.0)
    )
    worker = JobWorker(
        client, _complete, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    outcomes: list[Exception | None] = [_StatusError(status)] * 6 + [
        RuntimeError("transient"),
        RuntimeError("transient"),
    ]
    poll_times: list[float] = []

    async def poll() -> list[Any]:
        poll_times.append(clock.now())
        if not outcomes:
            worker.running = False
            return []
        outcome = outcomes.pop(0)
        if outcome is not None:
            raise outcome
        return []

    setattr(worker, "_poll_for_jobs", poll)  # noqa: B010 — bypass the method type
    worker.running = True
    await worker.poll_loop()
    # The probe after the 60 s window fails transiently: every later attempt is
    # spaced by the full auth window, not by the 2-4 s transient backoff.
    probe = poll_times[6]
    assert poll_times[7] - probe >= 60.0
    assert poll_times[8] - poll_times[7] >= 60.0


def test_seeded_jitter_stays_within_equal_jitter_bounds() -> None:
    client = CamundaAsyncClient(
        configuration=_config(None),
        random=SeededRandom(7),
    )
    worker = JobWorker(
        client, _complete, WorkerConfig(job_type="t", job_timeout_milliseconds=1000)
    )
    for n, d in enumerate([2.0, 4.0, 8.0, 16.0, 32.0, 60.0, 60.0], start=1):
        got = worker._activation_backoff_s(n)  # pyright: ignore[reportPrivateUsage]
        assert d / 2 <= got <= d


# --- consistency-enabled calls keep the bounded HTTP retry (review of #614) ---------


@pytest.mark.parametrize("code", [429, 503])
@pytest.mark.parametrize("budget", [1, 3])
def test_consistency_call_attempts_bounded_by_budget_sync(
    code: int, budget: int
) -> None:
    from camunda_orchestration_sdk.runtime.eventual import ConsistencyOptions
    from camunda_orchestration_sdk.semantic_types import ProcessInstanceKey

    script = _Script("/process-instances/1", [code])
    client = CamundaClient(
        configuration=_config(budget),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        client.get_process_instance(
            ProcessInstanceKey("1"),
            consistency=ConsistencyOptions(wait_up_to_ms=60_000),
        )
    assert script.hits == budget


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [429, 503])
@pytest.mark.parametrize("budget", [1, 3])
async def test_consistency_call_attempts_bounded_by_budget_async(
    code: int, budget: int
) -> None:
    from camunda_orchestration_sdk.runtime.eventual import ConsistencyOptions
    from camunda_orchestration_sdk.semantic_types import ProcessInstanceKey

    script = _Script("/process-instances/1", [code])
    client = CamundaAsyncClient(
        configuration=_config(budget),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        await client.get_process_instance(
            ProcessInstanceKey("1"),
            consistency=ConsistencyOptions(wait_up_to_ms=60_000),
        )
    assert script.hits == budget


def test_every_eventual_poll_call_wraps_bounded_retry() -> None:
    """Class guard: every consistency branch polls through the bounded HTTP retry."""
    import re

    src = _CLIENT_PY.read_text()
    calls = re.findall(r"=\s*(?:await\s+)?eventual_poll(?:_async)?\(([^()]*)\)", src)
    assert len(calls) >= 2
    for args in calls:
        assert "_invoke_bounded" in args and "retry_rate_limited=False" in args, args


# --- worker-managed activation keeps its own retry policy (review of #614) ----------


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [429, 503])
async def test_activate_jobs_makes_a_single_http_attempt(code: int) -> None:
    from camunda_orchestration_sdk.models.job_activation_request import (
        JobActivationRequest,
    )

    script = _Script("/jobs/activation", [code])
    client = CamundaAsyncClient(
        configuration=_config(5),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        await client.activate_jobs(
            data=JobActivationRequest(type_="t", timeout=1000, max_jobs_to_activate=1)
        )
    assert script.hits == 1


# --- HTTP retries stop at the consistency deadline (review of #614) ----------------


@pytest.mark.parametrize("is_async", [False, True])
def test_retry_helper_never_sleeps_past_deadline(is_async: bool) -> None:
    import asyncio

    from camunda_orchestration_sdk.runtime.http_retry import (
        call_with_retry_async,
        call_with_retry_sync,
    )

    clock = ManualClock()
    calls = 0

    def _fail() -> Any:
        nonlocal calls
        calls += 1
        raise errors.UnexpectedStatus(429, b"")

    async def _afail() -> Any:
        return _fail()

    deadline = clock.now() + 0.05  # every retry delay is >= 50 ms
    with pytest.raises(errors.UnexpectedStatus):
        if is_async:
            asyncio.run(
                call_with_retry_async(
                    _afail, 3, clock, SeededRandom(1), deadline=deadline
                )
            )
        else:
            call_with_retry_sync(_fail, 3, clock, SeededRandom(1), deadline=deadline)
    assert calls == 1


@pytest.mark.parametrize("is_async", [False, True])
def test_consistency_call_http_retry_respects_wait_window(is_async: bool) -> None:
    import asyncio

    from camunda_orchestration_sdk.runtime.eventual import ConsistencyOptions
    from camunda_orchestration_sdk.semantic_types import ProcessInstanceKey

    script = _Script("/process-instances/1", [429, 429, 200])
    transport = httpx.MockTransport(script)
    opts = ConsistencyOptions(wait_up_to_ms=50)
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus, TimeoutError)):
        if is_async:
            aclient = CamundaAsyncClient(
                configuration=_config(3),
                clock=ManualClock(),
                httpx_args={"transport": transport},
            )
            asyncio.run(
                aclient.get_process_instance(ProcessInstanceKey("1"), consistency=opts)
            )
        else:
            client = CamundaClient(
                configuration=_config(3),
                clock=ManualClock(),
                httpx_args={"transport": transport},
            )
            client.get_process_instance(ProcessInstanceKey("1"), consistency=opts)
    assert script.hits == 1


@pytest.mark.parametrize("is_async", [False, True])
def test_consistency_call_rechecks_deadline_after_admission(is_async: bool) -> None:
    """Admission that queues past the consistency deadline sends no request and
    releases the permit, for every consistency-enabled call (sync and async)."""
    import asyncio

    from camunda_orchestration_sdk.runtime.eventual import (
        ConsistencyOptions,
        EventualConsistencyTimeoutError,
    )
    from camunda_orchestration_sdk.semantic_types import ProcessInstanceKey

    script = _Script("/process-instances/1", [200])
    clock = ManualClock()
    kw: Any = {
        "configuration": _config(3),
        "clock": clock,
        "httpx_args": {"transport": httpx.MockTransport(script)},
    }
    client: Any = CamundaAsyncClient(**kw) if is_async else CamundaClient(**kw)
    bp: Any = client._bp
    orig_acquire, orig_release = bp.acquire, bp.release
    events: list[str] = []

    def _queued() -> None:
        clock.advance_sync(1.0)  # admission waited past the 50 ms window
        events.append("acquire")

    if is_async:

        async def aacquire() -> Any:
            _queued()
            return await orig_acquire()

        async def arelease(permit: Any) -> None:
            events.append("release")
            await orig_release(permit)

        bp.acquire, bp.release = aacquire, arelease
    else:

        def acquire() -> Any:
            _queued()
            return orig_acquire()

        def release(permit: Any) -> None:
            events.append("release")
            orig_release(permit)

        bp.acquire, bp.release = acquire, release
    opts = ConsistencyOptions(wait_up_to_ms=50)
    with pytest.raises(EventualConsistencyTimeoutError):
        if is_async:
            asyncio.run(
                client.get_process_instance(ProcessInstanceKey("1"), consistency=opts)
            )
        else:
            client.get_process_instance(ProcessInstanceKey("1"), consistency=opts)
    assert script.hits == 0
    assert events == ["acquire", "release"]


def test_every_consistency_closure_rechecks_deadline_after_acquire() -> None:
    """Class guard: every per-attempt closure in a consistency-enabled method checks
    the deadline after taking its permit, before HTTP I/O."""
    offenders: list[str] = []
    for name, fn in _client_methods().items():
        if not any(
            isinstance(a, ast.arg) and a.arg == "consistency" for a in ast.walk(fn)
        ):
            continue
        for f in ast.walk(fn):
            if not isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) or f is fn:
                continue
            src = ast.unparse(f)
            if ".acquire()" in src and "_deadline" not in src:
                offenders.append(name)
    assert offenders == []


# --- multipart (possibly one-shot stream) bodies are never retried (review of #614) -


def _multipart_ops() -> set[str]:
    api = _CLIENT_PY.parent / "api"
    return {p.stem for p in api.rglob("*.py") if ".to_multipart()" in p.read_text()}


def test_every_multipart_operation_makes_a_single_attempt() -> None:
    ops = _multipart_ops()
    assert {"create_deployment", "create_document", "create_documents"} <= ops
    methods = _client_methods()
    src = _CLIENT_PY.read_text()
    for name in ops:
        for cls in ("CamundaClient", "CamundaAsyncClient"):
            fn = methods[f"{cls}.{name}"]
            body = ast.get_source_segment(src, fn) or ""
            assert "resolve_max_attempts" not in body, (cls, name)
            assert "call_with_retry_" in body, (cls, name)


@pytest.mark.parametrize("code", [429, 503])
def test_create_deployment_upload_not_retried(code: int) -> None:
    from camunda_orchestration_sdk.models.create_deployment_data import (
        CreateDeploymentData,
    )
    from camunda_orchestration_sdk.types import File
    import io

    script = _Script("/deployments", [code])
    client = CamundaClient(
        configuration=_config(3),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus, BackpressureError)):
        client.create_deployment(
            data=CreateDeploymentData(
                resources=[File(payload=io.BytesIO(b"x"), file_name="a.bpmn")]
            )
        )
    assert script.hits == 1


# --- 429 is recorded before the attempt's permit is released (review of #614) -------


class _OrderLog:
    """Wraps the real gate and logs acquire / backpressure / release in call order."""

    def __init__(self, inner: Any, is_async: bool) -> None:
        self.inner = inner
        self.events: list[str] = []
        if is_async:

            async def acquire() -> Any:
                self.events.append("acquire")
                return await inner.acquire()

            async def release(token: Any = None) -> None:
                self.events.append("release")
                await inner.release(token)

            async def record_backpressure() -> None:
                self.events.append("backpressure")
                await inner.record_backpressure()

            async def record_healthy_hint() -> None:
                await inner.record_healthy_hint()
        else:

            def acquire() -> Any:  # type: ignore[misc]
                self.events.append("acquire")
                return inner.acquire()

            def release(token: Any = None) -> None:  # type: ignore[misc]
                self.events.append("release")
                inner.release(token)

            def record_backpressure() -> None:  # type: ignore[misc]
                self.events.append("backpressure")
                inner.record_backpressure()

            def record_healthy_hint() -> None:  # type: ignore[misc]
                inner.record_healthy_hint()

        self.acquire = acquire
        self.release = release
        self.record_backpressure = record_backpressure
        self.record_healthy_hint = record_healthy_hint


@pytest.mark.parametrize("is_async", [False, True], ids=["sync", "async"])
@pytest.mark.parametrize("consistency", [False, True], ids=["plain", "consistency"])
@pytest.mark.parametrize("code", [429, 503])
def test_retryable_failure_recorded_once_before_permit_release(
    is_async: bool, consistency: bool, code: int
) -> None:
    """Every retried not-applied attempt (429, or 503 with a body lacking
    ``RESOURCE_EXHAUSTED``) records backpressure while it still holds its permit, so a
    queued caller never wakes under the old cap, and each 429 is counted exactly once
    (not again by the retry callback or the outer handler)."""
    import asyncio

    from camunda_orchestration_sdk.runtime.eventual import ConsistencyOptions
    from camunda_orchestration_sdk.semantic_types import ProcessInstanceKey

    budget = 3
    script = _Script("/process-instances/1", [code])
    kwargs: dict[str, Any] = {
        "configuration": _config(budget),
        "clock": ManualClock(),
        "httpx_args": {"transport": httpx.MockTransport(script)},
    }
    opts = ConsistencyOptions(wait_up_to_ms=60_000) if consistency else None
    client: Any = CamundaAsyncClient(**kwargs) if is_async else CamundaClient(**kwargs)
    log = _OrderLog(client._bp, is_async)
    client._bp = log

    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)):
        if is_async:
            asyncio.run(
                client.get_process_instance(ProcessInstanceKey("1"), consistency=opts)
            )
        else:
            client.get_process_instance(ProcessInstanceKey("1"), consistency=opts)

    assert script.hits == budget
    retried = ["acquire", "backpressure", "release"] * (budget - 1)
    # A 429 is a backpressure signal even on the last attempt; a 503 whose body lacks
    # RESOURCE_EXHAUSTED only gates the client when it is retried.
    final = (
        ["acquire", "backpressure", "release"]
        if code == 429
        else ["acquire", "release"]
    )
    assert log.events == retried + final


# A not-applied failure (429 / 503) after an earlier unknown outcome (5xx, ...) must not
# be reported as "safe to resend": the first attempt may already have been applied. The
# final error is the earlier unknown outcome, for both fail-fast backpressure and a spent
# budget, on initiating and ordinary calls, sync and async.
_MIXED_CASES = [
    # (codes, max_attempts, retry_backpressure, expected hits)
    ([504, 429], 3, False, 2),  # initiating fail-fast on backpressure
    ([504, 503], 3, False, 2),
    ([504, 429], 2, True, 2),  # backpressure opt-in, budget spent
    ([502, 503, 429], 3, True, 3),
]


def _mixed_cfg(max_attempts: int, retry_bp: bool) -> Any:
    cfg = _config(max_attempts, retry_backpressure=retry_bp)
    cfg["CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME"] = "true"
    return cfg


@pytest.mark.parametrize("codes,max_attempts,retry_bp,hits", _MIXED_CASES)
def test_unknown_outcome_is_preserved_before_backpressure_sync(
    codes: list[int], max_attempts: int, retry_bp: bool, hits: int
) -> None:
    script = _Script("/process-instances", codes)
    client = CamundaClient(
        configuration=_mixed_cfg(max_attempts, retry_bp),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(Exception) as info:
        client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert not isinstance(info.value, BackpressureError)
    assert getattr(info.value, "status_code", None) == codes[0]
    assert script.hits == hits


@pytest.mark.asyncio
@pytest.mark.parametrize("codes,max_attempts,retry_bp,hits", _MIXED_CASES)
async def test_unknown_outcome_is_preserved_before_backpressure_async(
    codes: list[int], max_attempts: int, retry_bp: bool, hits: int
) -> None:
    script = _Script("/process-instances", codes)
    client = CamundaAsyncClient(
        configuration=_mixed_cfg(max_attempts, retry_bp),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(Exception) as info:
        await client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert not isinstance(info.value, BackpressureError)
    assert getattr(info.value, "status_code", None) == codes[0]
    assert script.hits == hits


def test_unknown_outcome_is_preserved_on_ordinary_budget_exhaustion() -> None:
    from camunda_orchestration_sdk.runtime.http_retry import call_with_retry_sync
    from camunda_orchestration_sdk.runtime.random_source import SeededRandom as _R

    class _E(Exception):
        def __init__(self, status_code: int) -> None:
            super().__init__(status_code)
            self.status_code = status_code

    seq = iter([_E(504), _E(429)])

    def invoke() -> None:
        raise next(seq)

    with pytest.raises(_E) as info:
        call_with_retry_sync(
            invoke, 2, ManualClock(), _R(1), retry_unknown_outcome=True
        )
    assert info.value.status_code == 504


# Any terminal rejection after an earlier unknown outcome -- an HTTP client error (409,
# 400, 404) or the SDK's own admission rejection -- must also surface that unknown
# outcome, in both retry loops, without retrying the terminal rejection.
def _terminal_rejections() -> list[Callable[[], Exception]]:
    from camunda_orchestration_sdk.runtime.pool_admission import PoolOverflowError

    class _E(Exception):
        def __init__(self, status_code: int) -> None:
            super().__init__(status_code)
            self.status_code = status_code

    return [
        lambda: _E(409),
        lambda: _E(400),
        lambda: _E(404),
        lambda: PoolOverflowError("pool full"),
    ]


class _Unknown(Exception):
    status_code = 504


@pytest.mark.parametrize("idx", range(4))
def test_unknown_outcome_is_preserved_before_terminal_rejection_sync(idx: int) -> None:
    from camunda_orchestration_sdk.runtime.http_retry import call_with_retry_sync

    seq = iter([_Unknown(), _terminal_rejections()[idx](), _Unknown()])
    calls = 0

    def invoke() -> None:
        nonlocal calls
        calls += 1
        raise next(seq)

    with pytest.raises(_Unknown) as info:
        call_with_retry_sync(
            invoke, 5, ManualClock(), SeededRandom(1), retry_unknown_outcome=True
        )
    assert info.value.__cause__ is not None
    assert calls == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("idx", range(4))
async def test_unknown_outcome_is_preserved_before_terminal_rejection_async(
    idx: int,
) -> None:
    from camunda_orchestration_sdk.runtime.http_retry import call_with_retry_async

    seq = iter([_Unknown(), _terminal_rejections()[idx](), _Unknown()])
    calls = 0

    async def invoke() -> None:
        nonlocal calls
        calls += 1
        raise next(seq)

    with pytest.raises(_Unknown) as info:
        await call_with_retry_async(
            invoke, 5, ManualClock(), SeededRandom(1), retry_unknown_outcome=True
        )
    assert info.value.__cause__ is not None
    assert calls == 2
