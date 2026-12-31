from __future__ import annotations

import asyncio
import threading
import re
import attrs
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from typing import Callable, Literal, Any, Coroutine, Union, Tuple
from collections.abc import Awaitable
from dataclasses import dataclass
import httpx
from .clock import Clock
from .random_source import RandomSource
from .logging import SdkLogger, NullLogger
from camunda_orchestration_sdk.models.job_activation_request_tenant_filter import (
    JobActivationRequestTenantFilter,
)
from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.models.job_completion_request import JobCompletionRequest
from . import contract_kernel as kernel
from .http_retry import DEFAULT_HTTP_RETRY_MAX_ATTEMPTS
from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient

_PRE_SEND_TRANSPORT_ERRORS: tuple[type[BaseException], ...] = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.PoolTimeout,
    httpx.UnsupportedProtocol,
)
UnfencedFailAndErrorRetry = Literal["off", "within-lease"]
TenantFilter = Literal["PROVIDED", "ASSIGNED"]
DEFAULT_UNFENCED_FAIL_AND_ERROR_RETRY: UnfencedFailAndErrorRetry = "off"
DEFAULT_JOB_COMMAND_RETRY_LEASE_MARGIN_MS = 2000

class JobCommandError(Exception):
    command: str
    job_key: object
    cause: BaseException
    def __init__(
        self, command: str, job_key: object, cause: BaseException, msg: str
    ) -> None: ...

class JobCommandRejected(JobCommandError):
    def __init__(self, command: str, job_key: object, cause: BaseException) -> None: ...

class JobCommandRetriesExhausted(JobCommandError):
    attempts: int
    def __init__(
        self, command: str, job_key: object, cause: BaseException, attempts: int
    ) -> None: ...

class JobCommandOutcomeUnknown(JobCommandError):
    def __init__(self, command: str, job_key: object, cause: BaseException) -> None: ...

class JobCommandJobNotFound(JobCommandError):
    def __init__(self, command: str, job_key: object, cause: BaseException) -> None: ...

def _job_command_status(exc: BaseException) -> int | None: ...
def _auth_status(exc: BaseException) -> int | None: ...

_RETRY_COMMANDS: dict[str, kernel.RetryCommand] = {
    "complete_job": "complete",
    "fail_job": "fail",
    "throw_job_error": "throw",
}
_NON_HTTP_STATUS = -1

def _kernel_status(exc: BaseException) -> tuple[int, bool]: ...
def classify_job_command_error(exc: BaseException) -> str: ...
def _lease_token_value(job: ActivatedJobResult) -> str | None: ...
def _job_deadline_ms(job: ActivatedJobResult) -> int | None: ...

_EFFECTIVE_EXECUTION_STRATEGY = Literal["thread", "process", "async"]
EXECUTION_STRATEGY = _EFFECTIVE_EXECUTION_STRATEGY | Literal["auto"]
ActionComplete = Tuple[
    Literal["complete"], Union[dict[str, Any], JobCompletionRequest, None]
]
ActionFail = Tuple[Literal["fail"], Tuple[str, int | None, int, dict[str, Any] | None]]
ActionError = Tuple[Literal["error"], Tuple[str, str, dict[str, Any] | None]]
ActionSubprocessError = Tuple[Literal["subprocess_error"], str]
ActionSkip = Tuple[Literal["skip"], str]
JobAction = Union[
    ActionComplete, ActionFail, ActionError, ActionSubprocessError, ActionSkip
]
_TERMINAL_JOB_COMMAND_OPERATIONS = frozenset(
    {"complete_job", "fail_job", "throw_job_error"}
)
_TERMINAL_JOB_COMMAND_PATH = re.compile(
    r"/jobs/([^/]+)/(?:completion|failure|error)/?$"
)

def _terminal_job_command_error(exc: BaseException, job_key: object) -> bool: ...
def _handler_exception_action(exc: Exception, job_key: object) -> JobAction: ...
@attrs.define
class JobContext(ActivatedJobResult):
    log: SdkLogger = attrs.field(factory=lambda: SdkLogger(NullLogger()))
    @classmethod
    def from_job(
        cls, job: ActivatedJobResult, logger: SdkLogger | None = None
    ) -> "JobContext": ...

@attrs.define
class ConnectedJobContext(JobContext):
    client: CamundaAsyncClient = attrs.field(kw_only=True, repr=False, eq=False)
    clock: Clock = attrs.field(kw_only=True, repr=False, eq=False)
    @classmethod
    def create(
        cls,
        job: ActivatedJobResult,
        client: Any,
        clock: Clock,
        logger: SdkLogger | None = None,
    ) -> "ConnectedJobContext": ...

AsyncJobContext = ConnectedJobContext

@attrs.define
class SyncJobContext(JobContext):
    client: CamundaClient = attrs.field(kw_only=True, repr=False, eq=False)
    clock: Clock = attrs.field(kw_only=True, repr=False, eq=False)
    @classmethod
    def create(
        cls,
        job: ActivatedJobResult,
        client: Any,
        clock: Clock,
        logger: SdkLogger | None = None,
    ) -> "SyncJobContext": ...

ConnectedAsyncJobHandler = Callable[
    [ConnectedJobContext],
    Coroutine[Any, Any, dict[str, Any] | JobCompletionRequest | None],
]
ConnectedSyncJobHandler = Callable[
    [SyncJobContext], dict[str, Any] | JobCompletionRequest | None
]
ConnectedJobHandler = ConnectedAsyncJobHandler | ConnectedSyncJobHandler
IsolatedAsyncJobHandler = Callable[
    [JobContext], Coroutine[Any, Any, dict[str, Any] | JobCompletionRequest | None]
]
IsolatedSyncJobHandler = Callable[
    [JobContext], dict[str, Any] | JobCompletionRequest | None
]
IsolatedJobHandler = IsolatedAsyncJobHandler | IsolatedSyncJobHandler
JobHandler = ConnectedJobHandler | IsolatedJobHandler
AsyncJobHandler = IsolatedAsyncJobHandler
SyncJobHandler = IsolatedSyncJobHandler

@dataclass
class WorkerConfig:
    job_type: str
    job_timeout_milliseconds: int | None = None
    request_timeout_milliseconds: int | None = None
    max_concurrent_jobs: int | None = None
    fetch_variables: list[str] | None = None
    worker_name: str | None = None
    with_lease: bool = False
    job_command_retry_unfenced_fail_and_error: UnfencedFailAndErrorRetry | None = None
    job_command_retry_lease_margin_ms: int | None = None
    tenant_ids: list[str] | None = None
    tenant_filter: JobActivationRequestTenantFilter | TenantFilter | None = None

def resolve_worker_config(config: WorkerConfig, configuration: Any) -> WorkerConfig: ...
@dataclass
class _ResolvedWorkerConfig:
    job_type: str
    job_timeout_milliseconds: int
    request_timeout_milliseconds: int
    max_concurrent_jobs: int
    fetch_variables: list[str] | None
    worker_name: str
    with_lease: bool
    job_command_retry_unfenced_fail_and_error: UnfencedFailAndErrorRetry = "off"
    job_command_retry_lease_margin_ms: int = DEFAULT_JOB_COMMAND_RETRY_LEASE_MARGIN_MS
    tenant_ids: list[str] | None = None
    tenant_filter: JobActivationRequestTenantFilter | None = None

def _parse_tenant_filter(
    value: JobActivationRequestTenantFilter | TenantFilter | None,
) -> JobActivationRequestTenantFilter | None: ...

class JobError(Exception):
    error_code: str
    message: str
    variables: dict[str, Any] | None
    def __init__(
        self,
        error_code: str,
        message: str = "",
        variables: dict[str, Any] | None = None,
    ) -> None: ...

class JobFailure(Exception):
    message: str
    retries: int | None
    retry_back_off: int
    variables: dict[str, Any] | None
    def __init__(
        self,
        message: str,
        retries: int | None = None,
        retry_back_off: int = 0,
        variables: dict[str, Any] | None = None,
    ) -> None: ...

_AUTO_COMMAND_NAMES = {
    "complete": "complete_job",
    "fail": "fail_job",
    "error": "throw_job_error",
}

class _AckFlag:
    __slots__ = ("value",)
    def __init__(self) -> None: ...

def _with_lease_token(
    kwargs: dict[str, Any],
    lease_token: str | None,
    body_factory: Callable[[], Any] | None = None,
) -> dict[str, Any]: ...
def _note_handler_command_error(
    scoped: object, job_key: object, exc: BaseException
) -> None: ...
def _record_terminal_command(scoped: object, job_key: object) -> None: ...
async def _scoped_send(
    scoped: object, command: str, job_key: object, send: Callable[[], Awaitable[object]]
) -> object: ...
def _scoped_send_sync(
    scoped: object, command: str, job_key: object, send: Callable[[], object]
) -> object: ...

class _JobScopedAsyncClient:
    def __init__(
        self,
        client: "CamundaAsyncClient",
        job_key: str,
        ack: _AckFlag,
        lease_token: str | None = None,
        send_command: Callable[
            [str, Callable[[], Awaitable[object]]], Awaitable[object]
        ]
        | None = None,
    ) -> None: ...
    def __getattr__(self, name: str) -> Any: ...
    def _fence(
        self,
        job_key: Any,
        kwargs: dict[str, Any],
        body_factory: Callable[[], Any] | None = None,
    ) -> dict[str, Any]: ...
    async def complete_job(self, job_key: Any, **kwargs: Any) -> Any: ...
    async def fail_job(self, job_key: Any, **kwargs: Any) -> Any: ...
    async def throw_job_error(self, job_key: Any, **kwargs: Any) -> Any: ...

class _JobScopedSyncClient:
    def __init__(
        self,
        client: "CamundaClient",
        job_key: str,
        ack: _AckFlag,
        lease_token: str | None = None,
        send_command: Callable[[str, Callable[[], object]], object] | None = None,
    ) -> None: ...
    def __getattr__(self, name: str) -> Any: ...
    def _fence(
        self,
        job_key: Any,
        kwargs: dict[str, Any],
        body_factory: Callable[[], Any] | None = None,
    ) -> dict[str, Any]: ...
    def complete_job(self, job_key: Any, **kwargs: Any) -> Any: ...
    def fail_job(self, job_key: Any, **kwargs: Any) -> Any: ...
    def throw_job_error(self, job_key: Any, **kwargs: Any) -> Any: ...

def _execute_task_isolated(
    callback: JobHandler, job_context: JobContext
) -> JobAction | None: ...
def _retrieve_task_exception(task: "asyncio.Task[Any]") -> None: ...

class JobWorker:
    callback: JobHandler
    config: _ResolvedWorkerConfig
    client: "CamundaAsyncClient"
    logger: SdkLogger
    semaphore: asyncio.Semaphore
    running: bool
    polling_task: asyncio.Task[None] | None
    lock: threading.Lock
    _strategy: _EFFECTIVE_EXECUTION_STRATEGY = "async"
    def __init__(
        self,
        client: "CamundaAsyncClient",
        callback: JobHandler,
        config: WorkerConfig,
        logger: SdkLogger | None = None,
        execution_strategy: EXECUTION_STRATEGY = "auto",
        startup_jitter_max_seconds: float = 0,
        clock: Clock | None = None,
        random: RandomSource | None = None,
    ) -> None: ...
    @property
    def thread_pool(self) -> ThreadPoolExecutor: ...
    @property
    def process_pool(self) -> ProcessPoolExecutor: ...
    @property
    def worker_loop(self) -> asyncio.AbstractEventLoop: ...
    def _run_worker_loop(self) -> None: ...
    def _shutdown_pool(
        self, pool: ThreadPoolExecutor | ProcessPoolExecutor
    ) -> bool: ...
    def close(self) -> None: ...
    def __enter__(self) -> "JobWorker": ...
    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None: ...
    async def __aenter__(self) -> "JobWorker": ...
    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None: ...
    def _determine_strategy(self) -> _EFFECTIVE_EXECUTION_STRATEGY: ...
    def _validate_strategy(self) -> None: ...
    def _get_sync_client(self) -> "CamundaClient": ...
    @property
    def active_jobs(self) -> int: ...
    @active_jobs.setter
    def active_jobs(self, value: int) -> None: ...
    def _decrement_active_jobs(self) -> None: ...
    def start(self) -> None: ...
    async def _start_with_jitter(self, jitter: float) -> None: ...
    def stop(self) -> None: ...
    async def aclose(self) -> None: ...
    async def poll_loop(self) -> None: ...
    _activation_backoff_base_ms: int = 2000
    _activation_backoff_max_ms: int = 60_000
    _auth_backoff_base_ms: int = 2000
    _auth_backoff_cap_ms: int = 60_000
    _idle_poll_wait_s: float = 0.1
    def _now_ms(self) -> int: ...
    def _auth_rejected_s(self) -> float: ...
    def _auth_probe_wait_s(self) -> float: ...
    def _auth_request_ok(self) -> None: ...
    def _activation_backoff_s(self, consecutive_errors: int) -> float: ...
    async def _poll_for_jobs(self) -> None: ...
    _job_command_max_attempts: int = DEFAULT_HTTP_RETRY_MAX_ATTEMPTS
    _job_command_backoff_base_s: float = 0.2
    _job_command_backoff_max_s: float = 5.0
    def _job_command_run(
        self,
        command: str,
        job_key: object,
        lease_token: str | None,
        deadline_ms: int | None,
    ) -> "_JobCommandRetryRun": ...
    async def _send_job_command(
        self,
        command: str,
        job_key: object,
        send: Callable[[], Awaitable[object]],
        *,
        lease_token: str | None = None,
        deadline_ms: int | None = None,
    ) -> object: ...
    def _send_job_command_sync(
        self,
        command: str,
        job_key: object,
        send: Callable[[], object],
        *,
        lease_token: str | None = None,
        deadline_ms: int | None = None,
    ) -> object: ...
    async def _execute_job(self, job_item: ActivatedJobResult) -> None: ...

class _JobCommandRetryRun:
    def __init__(
        self,
        worker: "JobWorker",
        command: str,
        job_key: object,
        lease_token: str | None,
        deadline_ms: int | None,
    ) -> None: ...
    def _retry_blocked(self, at_s: float) -> bool: ...
    def _stop_at_lease(self, exc: BaseException) -> JobCommandError: ...
    def admission_budget_s(self) -> float | None: ...
    def before_send(self) -> None: ...
    def _backoff_ms(self) -> tuple[int, int]: ...
    def _after_pool_rejection(self, exc: Exception) -> float: ...
    def after_error(self, exc: Exception) -> float | None: ...
