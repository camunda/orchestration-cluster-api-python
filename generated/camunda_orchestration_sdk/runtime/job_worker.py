from __future__ import annotations
import asyncio
import copy
import inspect
import threading
import functools
import re
import attrs
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from typing import (
    Callable,
    Literal,
    Any,
    TYPE_CHECKING,
    cast,
    Coroutine,
    Union,
    Tuple,
)
from collections.abc import Awaitable
from dataclasses import dataclass
import httpx
from .clock import Clock
from .pool_admission import admission_deadline, is_pool_overflow
from .random_source import RandomSource
from .logging import SdkLogger, NullLogger, create_logger
from camunda_orchestration_sdk.models.job_activation_request import JobActivationRequest
from camunda_orchestration_sdk.models.job_activation_request_tenant_filter import (
    JobActivationRequestTenantFilter,
)
from camunda_orchestration_sdk.models.activated_job_result import (
    ActivatedJobResult,
)
from camunda_orchestration_sdk.models.job_completion_request import JobCompletionRequest
from camunda_orchestration_sdk.models.job_completion_request_variables import (
    JobCompletionRequestVariables,
)
from camunda_orchestration_sdk.models.job_fail_request import JobFailRequest
from camunda_orchestration_sdk.models.job_error_request import JobErrorRequest
from camunda_orchestration_sdk.types import UNSET, Unset
from camunda_orchestration_sdk.errors import MissingRequiredFieldError
from camunda_orchestration_sdk.semantic_types import JobLeaseToken
from .backpressure import is_backpressure_error
from . import contract_kernel as kernel
from .http_retry import DEFAULT_HTTP_RETRY_MAX_ATTEMPTS, resolve_max_attempts
from .present_when import LeaseNotHonoredError, require_lease_presence

if TYPE_CHECKING:
    from collections.abc import Mapping

    from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient


# --- Job command retry policy (issues #498, #501) -----------------------------------------
# Error classes: "retry" = NOT applied (429 / 503 / connect failure before send); "unknown" =
# may have been applied (500 / 502 / 504, read timeout, reset after send); "not_found" = 404.
#
# | command          | lease token present        | no lease token                         |
# | complete_job     | retry not-applied, unknown | retry not-applied, unknown             |
# | fail_job         | retry not-applied, unknown | retry not-applied; unknown per switch  |
# | throw_job_error  | retry not-applied, unknown | same as fail_job                       |
#
# A token fences the command, so a retry cannot act on someone else's activation. A
# complete only reports finished side effects, so retrying it is at-least-once at worst.
# An unfenced fail / throw-error retried after the lease expired could hit another
# worker's activation, so it is retried after an unknown outcome only when the switch is
# "within-lease", and then only until the job deadline - margin. Other retries use the
# normal attempt budget.
#
# The decisions themselves live in the contract kernel (``contract_kernel.retry_step``,
# issue #517). This module only maps an exception to the kernel's ``(status, request_sent)``
# arguments, applies jitter and sleeps.
# Transport errors raised before the request was sent (connection never established).
_PRE_SEND_TRANSPORT_ERRORS: tuple[type[BaseException], ...] = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.PoolTimeout,
    httpx.UnsupportedProtocol,
)


UnfencedFailAndErrorRetry = Literal["off", "within-lease"]
"""Retry policy for ``fail_job`` / ``throw_job_error`` sent WITHOUT a job lease token after
an unknown outcome (issue #501). ``"off"`` never retries them; ``"within-lease"`` retries
them only until the job's deadline minus the lease margin."""

TenantFilter = Literal["PROVIDED", "ASSIGNED"]
"""String form of ``JobActivationRequestTenantFilter``, accepted by ``WorkerConfig``."""

DEFAULT_UNFENCED_FAIL_AND_ERROR_RETRY: UnfencedFailAndErrorRetry = "off"
DEFAULT_JOB_COMMAND_RETRY_LEASE_MARGIN_MS = 2000


class JobCommandError(Exception):
    """An error raised by one of the worker's own job commands (complete / fail / throw
    error), as opposed to an error raised by the handler. The worker never answers one of
    these with ``fail_job``: the command may have landed, or the engine is unreachable."""

    command: str
    job_key: object
    cause: BaseException

    def __init__(
        self, command: str, job_key: object, cause: BaseException, msg: str
    ) -> None:
        super().__init__(msg)
        self.command = command
        self.job_key = job_key
        self.cause = cause


class JobCommandRejected(JobCommandError):
    """A job command was definitely rejected (e.g. 400, 409 on a first attempt)."""

    def __init__(self, command: str, job_key: object, cause: BaseException) -> None:
        super().__init__(
            command,
            job_key,
            cause,
            f"{command} for job {job_key}: rejected ({cause!r})",
        )


class JobCommandRetriesExhausted(JobCommandError):
    """A job command was retried until its budget ran out without a definite outcome."""

    attempts: int

    def __init__(
        self, command: str, job_key: object, cause: BaseException, attempts: int
    ) -> None:
        super().__init__(
            command,
            job_key,
            cause,
            f"{command} for job {job_key}: outcome unknown after {attempts} attempts",
        )
        self.attempts = attempts


class JobCommandOutcomeUnknown(JobCommandError):
    """A job command's outcome is unknown: it may or may not have been applied."""

    def __init__(self, command: str, job_key: object, cause: BaseException) -> None:
        super().__init__(
            command,
            job_key,
            cause,
            f"{command} for job {job_key}: outcome unknown ({cause!r})",
        )


class JobCommandJobNotFound(JobCommandError):
    """A job command got 404: the job was already completed, failed or timed out."""

    def __init__(self, command: str, job_key: object, cause: BaseException) -> None:
        super().__init__(
            command, job_key, cause, f"{command} for job {job_key}: job not found"
        )


def _job_command_status(exc: BaseException) -> int | None:
    status = getattr(exc, "status_code", None)
    return status if isinstance(status, int) else None


def _auth_status(exc: BaseException) -> int | None:
    """The HTTP status of an auth rejection (401/403), else ``None``."""
    status = _job_command_status(exc)
    if status is None and isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
    if status is not None and kernel.classify_activate_error(status) == "auth":
        return status
    return None


# SDK operation name -> the kernel's retry command.
_RETRY_COMMANDS: dict[str, kernel.RetryCommand] = {
    "complete_job": "complete",
    "fail_job": "fail",
    "throw_job_error": "throw",
}


# Status passed to the kernel for an error that is neither HTTP nor transport: it is no
# retryable, unknown-outcome or not-found status, so the kernel answers ``terminal``.
_NON_HTTP_STATUS = -1


def _kernel_status(exc: BaseException) -> tuple[int, bool]:
    """Map a job command failure onto the kernel's ``(status, request_sent)``; status 0 is
    a transport error."""
    if is_pool_overflow(exc):
        # Local admission rejection (FAIL_FAST / WAIT deadline): never retried.
        return _NON_HTTP_STATUS, False
    if isinstance(exc, Exception) and is_backpressure_error(exc):
        # 500/503 + RESOURCE_EXHAUSTED is backpressure: the command was rejected, not applied.
        return 429, True
    status = _job_command_status(exc)
    if status is not None:
        return status, True
    if isinstance(exc, _PRE_SEND_TRANSPORT_ERRORS):
        return 0, False
    if isinstance(exc, httpx.TransportError):
        # Read/write timeouts, resets, protocol errors: the request may have been sent.
        return 0, True
    return _NON_HTTP_STATUS, True


def classify_job_command_error(exc: BaseException) -> str:
    """Classify a job command failure: ``"retry"`` (not applied, safe to retry),
    ``"unknown"`` (may have been applied, never retry), ``"not_found"`` (404) or
    ``"other"`` (a definite rejection or a non-transport error)."""
    status, sent = _kernel_status(exc)
    if kernel.is_job_command_retryable(status, sent):
        return "retry"
    if status == 404:
        return "not_found"
    if kernel.is_job_command_outcome_unknown(status, sent):
        return "unknown"
    return "other"


def _lease_token_value(job: ActivatedJobResult) -> str | None:
    """The lease token on an activated job as a plain string, or ``None`` when the job was
    not leased. ``JobLeaseToken`` subclasses ``str``, so an ``isinstance`` check also treats
    an absent (``None``/``Unset``) token as not leased."""
    token = getattr(job, "job_lease_token", None)
    if not isinstance(token, str):
        return None
    return token or None


def _job_deadline_ms(job: ActivatedJobResult) -> int | None:
    """The activated job's deadline (epoch ms), or ``None`` when it is not available."""
    deadline = getattr(job, "deadline", None)
    if isinstance(deadline, bool) or not isinstance(deadline, int):
        return None
    return deadline


_EFFECTIVE_EXECUTION_STRATEGY = Literal["thread", "process", "async"]
EXECUTION_STRATEGY = _EFFECTIVE_EXECUTION_STRATEGY | Literal["auto"]

# Define action types for type narrowing
ActionComplete = Tuple[
    Literal["complete"], Union[dict[str, Any], JobCompletionRequest, None]
]
ActionFail = Tuple[Literal["fail"], Tuple[str, int | None, int, dict[str, Any] | None]]
ActionError = Tuple[Literal["error"], Tuple[str, str, dict[str, Any] | None]]
ActionSubprocessError = Tuple[Literal["subprocess_error"], str]
# The handler raised an error from a terminal job command it sent itself (for example via
# a captured client): the command may have landed, so the worker sends nothing for the job.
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


def _terminal_job_command_error(exc: BaseException, job_key: object) -> bool:
    """Whether ``exc`` (or an exception it chains) came from a terminal job command
    (complete / fail / throw error) the handler sent itself, for instance through a client
    it captured instead of ``job.client``. Such a command may already have landed, so the
    worker must not follow the handler's error with a ``fail_job`` for the same job.

    Only errors that leave the command possibly applied count (unknown outcome or 404); a
    definite rejection or a not-applied response is an ordinary handler error. The error
    must name both a terminal job-command operation and THIS job (issue #501: classify by
    operation and target job). A command the handler sent for another job, or an error that
    does not say which job it targeted (a plain ``ApiError``), is an ordinary handler error."""
    from camunda_orchestration_sdk.errors import ApiError

    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        if isinstance(current, JobCommandError):
            if str(current.job_key) == str(job_key):
                return True
            current = current.__cause__ or current.__context__
            continue
        may_have_landed = classify_job_command_error(current) in (
            "unknown",
            "not_found",
        )
        target = getattr(current, "job_key", None)
        if (
            may_have_landed
            and isinstance(current, ApiError)
            and current.operation_id in _TERMINAL_JOB_COMMAND_OPERATIONS
            and target is not None
            and str(target) == str(job_key)
        ):
            return True
        if may_have_landed and isinstance(current, httpx.RequestError):
            try:
                request = current.request
            except RuntimeError:
                request = None
            if request is not None and request.method == "POST":
                match = _TERMINAL_JOB_COMMAND_PATH.search(request.url.path)
                if match is not None and match.group(1) == str(job_key):
                    return True
        current = current.__cause__ or current.__context__
    return False


def _handler_exception_action(exc: Exception, job_key: object) -> JobAction:
    """The action for a handler's uncaught, non-``JobError``/``JobFailure`` exception."""
    if _terminal_job_command_error(exc, job_key):
        return ("skip", str(exc))
    return ("fail", (str(exc), None, 0, None))


@attrs.define
class JobContext(ActivatedJobResult):
    """Read-only context for a job execution.

    Deliberately has no ``clock``. This is the context handed to ``process`` handlers, so it
    is pickled across a process boundary, and a clock owns a lock (and, once pinned, a live
    connection to an engine) -- neither of which survives the trip. Handlers that need the
    injected clock run under the ``async`` or ``thread`` strategies, whose contexts carry
    one; see :class:`ConnectedJobContext` and :class:`SyncJobContext`.

    **Trust model of the** ``process`` **strategy.** Pickle is used across that boundary, and
    nowhere else in the SDK. Both ends are worker processes the SDK itself starts, linked only
    by the private queues of the ``ProcessPoolExecutor`` that connects them:

    * *Parent to child:* the handler and this context. The context is built from the
      server's activated-job JSON, but that JSON is parsed with ``json`` and only the parsed
      result is pickled. Job variables and custom headers stay plain ``dict`` / ``list`` /
      ``str`` / ``int`` / ``float`` / ``bool`` / ``None`` values; they are never deserialised
      into arbitrary classes. Everything else in the context is an SDK model, an enum, a
      semantic-type string (such as ``JobKey``) or the logger (which pickles as a silent
      ``NullLogger``). Which classes unpickling instantiates is decided by the types of the
      objects the worker built, never by what the job data says.
    * *Child to parent:* the handler's result, which is whatever the handler returns (or the
      failure or error details it raised). **This is the one place pickle carries data that
      user code controls**: a handler's return value is pickled in the child and unpickled in
      the worker's parent process. The handler, and every library it uses, is therefore
      inside the trust boundary. Return a ``dict`` of JSON-compatible values or a
      ``JobCompletionRequest``, not arbitrary objects.
    * *Never unpickled:* bytes from the server, the OAuth token cache (JSON), configuration
      or environment files, or any other source outside the worker's own process pool.

    The SDK's acceptance tests guard these properties: they fail if the SDK gains a pickle
    loader or its own inter-process channel, if a process pool is configured with anything
    but a worker count, or if a ``JobContext`` holds anything but JSON data and SDK types.

    Attributes:
        log: A scoped logger bound to this job's context (job type, job key).
            Use ``job.log.info(...)`` etc. inside your handler to emit
            structured log messages.
        variables: The variables visible to the task scope. **Untrusted input:** their
            content is set by whoever started or advanced the process instance. The SDK
            parses them with ``json`` into plain ``dict`` / ``list`` / ``str`` / ``int``
            / ``float`` / ``bool`` / ``None`` values and never instantiates a class from
            the payload, and each job gets its own context -- but it enforces no size or
            depth limit and validates nothing against a schema. Bound what a worker
            receives with ``WorkerConfig.fetch_variables``, bound your own recursion if
            you walk a variable, and validate with
            ``MyModel.model_validate(job.variables.to_dict())``. See "Job Variables Are
            Untrusted Input" in the README.
        custom_headers: The task headers defined in the BPMN model at modelling time.
            Not caller-supplied like ``variables``, so they are trustworthy as far as
            control over who may deploy a process definition goes; the SDK checks them
            no more than it checks variables.
    """

    log: SdkLogger = attrs.field(factory=lambda: SdkLogger(NullLogger()))

    @classmethod
    def from_job(
        cls, job: ActivatedJobResult, logger: SdkLogger | None = None
    ) -> "JobContext":
        # Extract init fields from the parent data class
        init_fields = {
            f.name: getattr(job, f.name)
            for f in attrs.fields(ActivatedJobResult)
            if f.init
        }
        if logger is not None:
            init_fields["log"] = logger
        return cls(**init_fields)


@attrs.define
class ConnectedJobContext(JobContext):
    """Context for **async** handlers — includes an async client reference.

    Extends :class:`JobContext` with a ``client`` attribute that provides
    access to the Camunda API from within an async job handler.  Use
    ``await job.client.method(...)`` to call API methods.

    This context is provided when the execution strategy is ``"async"``.
    For ``"thread"`` handlers, see :class:`SyncJobContext`.
    For ``"process"`` handlers, see :class:`JobContext`.

    Attributes:
        clock: The worker's clock. Await ``job.clock.sleep(...)`` rather than
            ``asyncio.sleep(...)`` so a handler that waits follows engine time when the
            engine's clock is pinned, instead of stalling on the real one.

            For short in-handler coordination only -- spacing a retry, waiting on a resource
            to settle. A long or business wait belongs in the process as a BPMN timer event:
            a handler holding a job for minutes occupies a worker slot, risks the job
            timeout expiring underneath it, and hides the wait from the process model where
            it cannot be seen or changed.
    """

    client: CamundaAsyncClient = attrs.field(kw_only=True, repr=False, eq=False)
    clock: Clock = attrs.field(kw_only=True, repr=False, eq=False)

    @classmethod
    def create(
        cls,
        job: ActivatedJobResult,
        client: Any,
        clock: Clock,
        logger: SdkLogger | None = None,
    ) -> "ConnectedJobContext":
        init_fields = {
            f.name: getattr(job, f.name)
            for f in attrs.fields(ActivatedJobResult)
            if f.init
        }
        if logger is not None:
            init_fields["log"] = logger
        init_fields["client"] = client
        init_fields["clock"] = clock
        return cls(**init_fields)


# Backward-compatible alias
AsyncJobContext = ConnectedJobContext


@attrs.define
class SyncJobContext(JobContext):
    """Context for **thread** handlers — includes a sync client reference.

    Extends :class:`JobContext` with a ``client`` attribute that provides
    access to the Camunda API from within a synchronous (thread) handler.
    Call ``job.client.method(...)`` directly — no ``await`` needed.

    This context is provided when the execution strategy is ``"thread"``.
    For ``"async"`` handlers, see :class:`ConnectedJobContext`.
    For ``"process"`` handlers, see :class:`JobContext`.

    Attributes:
        clock: The worker's clock. Call ``job.clock.sleep_sync(...)`` rather than
            ``time.sleep(...)`` so a handler that waits follows engine time when the
            engine's clock is pinned, instead of stalling on the real one.

            For short in-handler coordination only -- spacing a retry, waiting on a resource
            to settle. A long or business wait belongs in the process as a BPMN timer event:
            a handler holding a job for minutes occupies a worker slot, risks the job
            timeout expiring underneath it, and hides the wait from the process model where
            it cannot be seen or changed.
    """

    client: CamundaClient = attrs.field(kw_only=True, repr=False, eq=False)
    clock: Clock = attrs.field(kw_only=True, repr=False, eq=False)

    @classmethod
    def create(
        cls,
        job: ActivatedJobResult,
        client: Any,
        clock: Clock,
        logger: SdkLogger | None = None,
    ) -> "SyncJobContext":
        init_fields = {
            f.name: getattr(job, f.name)
            for f in attrs.fields(ActivatedJobResult)
            if f.init
        }
        if logger is not None:
            init_fields["log"] = logger
        init_fields["client"] = client
        init_fields["clock"] = clock
        return cls(**init_fields)


# ---------------------------------------------------------------------------
# Handler type aliases
# ---------------------------------------------------------------------------

# Handlers that accept ConnectedJobContext (async strategy).
ConnectedAsyncJobHandler = Callable[
    [ConnectedJobContext],
    Coroutine[Any, Any, dict[str, Any] | JobCompletionRequest | None],
]
# Handlers that accept SyncJobContext (thread strategy).
ConnectedSyncJobHandler = Callable[
    [SyncJobContext], dict[str, Any] | JobCompletionRequest | None
]
ConnectedJobHandler = ConnectedAsyncJobHandler | ConnectedSyncJobHandler

# Handlers that accept only JobContext (process strategy).
# A handler typed with ConnectedJobContext will NOT satisfy this type.
IsolatedAsyncJobHandler = Callable[
    [JobContext], Coroutine[Any, Any, dict[str, Any] | JobCompletionRequest | None]
]
IsolatedSyncJobHandler = Callable[
    [JobContext], dict[str, Any] | JobCompletionRequest | None
]
IsolatedJobHandler = IsolatedAsyncJobHandler | IsolatedSyncJobHandler

# Internal union — used by JobWorker internals.
JobHandler = ConnectedJobHandler | IsolatedJobHandler

# Keep the old names usable for backward compat in user code
AsyncJobHandler = IsolatedAsyncJobHandler
SyncJobHandler = IsolatedSyncJobHandler


@dataclass
class WorkerConfig:
    """User-facing configuration.

    Fields left as ``None`` inherit the global default from
    ``CAMUNDA_WORKER_*`` environment variables (or the client constructor),
    falling back to the hardcoded SDK default when neither is set.
    """

    job_type: str
    """Job type to activate and process."""
    job_timeout_milliseconds: int | None = None
    """How long the job is reserved for this worker only. Falls back to
    ``CAMUNDA_WORKER_TIMEOUT`` env var if not set."""
    request_timeout_milliseconds: int | None = None
    """Long-poll request timeout in milliseconds. Falls back to
    ``CAMUNDA_WORKER_REQUEST_TIMEOUT`` env var, then ``0``."""
    max_concurrent_jobs: int | None = None
    """Max jobs executing at once. Falls back to
    ``CAMUNDA_WORKER_MAX_CONCURRENT_JOBS`` env var, then ``10``."""
    fetch_variables: list[str] | None = None
    worker_name: str | None = None
    """Worker identifier. Falls back to ``CAMUNDA_WORKER_NAME`` env var,
    then ``"camunda-python-sdk-worker"``."""
    with_lease: bool = False
    """Activate jobs with a lease. Each job then carries a lease token that the worker sends
    back on complete, fail, and throw-error, so the engine can fence the command against a
    superseded activation. Off by default, matching the engine. Requires a server that
    supports job leases: rather than degrade to unfenced commands, a worker that asked for a
    lease and is handed a job without a token raises ``LeaseNotHonoredError``."""
    job_command_retry_unfenced_fail_and_error: UnfencedFailAndErrorRetry | None = None
    """Whether ``fail_job`` / ``throw_job_error`` sent without a lease token are retried after
    an unknown outcome: ``"off"`` or ``"within-lease"``. Falls back to
    ``CAMUNDA_JOB_COMMAND_RETRY_UNFENCED`` (client config, then env), then ``"off"``."""
    job_command_retry_lease_margin_ms: int | None = None
    """With ``"within-lease"``, retries stop at the job deadline minus this margin. Falls back
    to ``CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS``, then ``2000``."""
    tenant_ids: list[str] | None = None
    """Tenants to activate jobs for. When set, replaces the client default for this worker
    only. ``None`` or an empty list uses the client default, as for a direct
    ``activate_jobs`` call: ``CAMUNDA_TENANT_IDS``, then ``[CAMUNDA_TENANT_ID]``, then
    ``["<default>"]``."""
    tenant_filter: JobActivationRequestTenantFilter | TenantFilter | None = None
    """Which tenants the server activates jobs for. ``"PROVIDED"`` uses ``tenant_ids`` (or
    the client default). ``"ASSIGNED"`` uses every tenant assigned to the authenticated
    principal; the server then ignores ``tenant_ids``. ``None`` sends no filter, which the
    server treats as ``"PROVIDED"``. Requires Camunda 8.9 or later."""


def resolve_worker_config(
    config: WorkerConfig,
    configuration: Any,
) -> WorkerConfig:
    """Return a new WorkerConfig with ``None`` fields filled from *configuration*.

    Precedence: explicit field value > ``CAMUNDA_WORKER_*`` config > hardcoded default.
    Raises ``ValueError`` if ``job_timeout_milliseconds`` is still unset after merging.
    """

    job_timeout = config.job_timeout_milliseconds
    if job_timeout is None:
        job_timeout = getattr(configuration, "CAMUNDA_WORKER_TIMEOUT", None)
    if job_timeout is None:
        raise ValueError(
            "job_timeout_milliseconds is required: set it on WorkerConfig "
            "or via CAMUNDA_WORKER_TIMEOUT environment variable."
        )

    def _pick(explicit: Any, env_attr: str, default: Any) -> Any:
        if explicit is not None:
            return explicit
        env_val = getattr(configuration, env_attr, None)
        if env_val is not None:
            return env_val
        return default

    return WorkerConfig(
        job_type=config.job_type,
        job_timeout_milliseconds=job_timeout,
        request_timeout_milliseconds=_pick(
            config.request_timeout_milliseconds,
            "CAMUNDA_WORKER_REQUEST_TIMEOUT",
            0,
        ),
        max_concurrent_jobs=_pick(
            config.max_concurrent_jobs,
            "CAMUNDA_WORKER_MAX_CONCURRENT_JOBS",
            10,
        ),
        fetch_variables=config.fetch_variables,
        worker_name=_pick(
            config.worker_name,
            "CAMUNDA_WORKER_NAME",
            "camunda-python-sdk-worker",
        ),
        with_lease=config.with_lease,
        job_command_retry_unfenced_fail_and_error=_pick(
            config.job_command_retry_unfenced_fail_and_error,
            "CAMUNDA_JOB_COMMAND_RETRY_UNFENCED",
            DEFAULT_UNFENCED_FAIL_AND_ERROR_RETRY,
        ),
        job_command_retry_lease_margin_ms=_pick(
            config.job_command_retry_lease_margin_ms,
            "CAMUNDA_JOB_COMMAND_RETRY_LEASE_MARGIN_MS",
            DEFAULT_JOB_COMMAND_RETRY_LEASE_MARGIN_MS,
        ),
        tenant_ids=config.tenant_ids,
        tenant_filter=config.tenant_filter,
    )


@dataclass
class _ResolvedWorkerConfig:
    """Internal config with all defaults applied (no Optional sentinels)."""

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
) -> JobActivationRequestTenantFilter | None:
    if value is None:
        return None
    try:
        return JobActivationRequestTenantFilter(value)
    except ValueError:
        raise ValueError(
            f"tenant_filter must be 'PROVIDED' or 'ASSIGNED', got {value!r}"
        ) from None


class JobError(Exception):
    """Raise this exception to throw a BPMN error."""

    error_code: str
    message: str
    variables: dict[str, Any] | None

    def __init__(
        self,
        error_code: str,
        message: str = "",
        variables: dict[str, Any] | None = None,
    ):
        self.error_code = error_code
        self.message = message
        self.variables = variables
        super().__init__(f"JobError[{error_code}]: {message}")


class JobFailure(Exception):
    """Raise this exception to explicitly fail a job with custom retries/backoff."""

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
    ):
        self.message = message
        self.retries = retries
        self.retry_back_off = retry_back_off
        self.variables = variables
        super().__init__(f"JobFailure: {message}")


_AUTO_COMMAND_NAMES = {
    "complete": "complete_job",
    "fail": "fail_job",
    "error": "throw_job_error",
}


class _AckFlag:
    """Mutable flag shared between a job-scoped client wrapper and the worker dispatch."""

    __slots__ = ("value",)

    def __init__(self) -> None:
        self.value = False


def _with_lease_token(
    kwargs: dict[str, Any],
    lease_token: str | None,
    body_factory: Callable[[], Any] | None = None,
) -> dict[str, Any]:
    """Populate the lease token on an outgoing fenced-command body.

    A handler that finishes its own job through ``job.client`` must still present the token,
    or the engine rejects the command. ``complete_job`` and ``fail_job`` accept an omitted
    body, so for a leased job the empty body is synthesized rather than dropping the fencing.

    The body is copied before injection: the token identifies *this* activation, and a
    handler that reuses one request object across jobs would otherwise carry the first job's
    token forward onto the next. For the same reason the current job's token always wins —
    a token already on the body is either a leaked one or a mismatched one, both wrong here.
    """
    if lease_token is None:
        return kwargs
    data = kwargs.get("data")
    if data is None or isinstance(data, Unset):
        if body_factory is None:
            return kwargs
        data = body_factory()
    elif hasattr(data, "job_lease_token"):
        data = copy.copy(data)
    else:
        return kwargs
    data.job_lease_token = JobLeaseToken(lease_token)
    return {**kwargs, "data": data}


def _note_handler_command_error(
    scoped: object, job_key: object, exc: BaseException
) -> None:
    """A handler's own job command for this job failed. Whatever the error (rejected, outcome
    unknown, job gone, retries exhausted), the worker must not follow it with an automatic
    complete/fail/throw for this activation, whether the handler catches the error and
    returns or lets it propagate: that follow-up could undo a success, hit a 404, or turn a
    command error into an unintended ``fail_job``. A command for another job is the
    handler's own business and leaves this job's dispatch untouched."""
    if job_key != object.__getattribute__(scoped, "_job_key"):
        return
    object.__getattribute__(scoped, "_ack").value = True


def _record_terminal_command(scoped: object, job_key: object) -> None:
    """Record in the per-activation command ledger that the handler sent a terminal
    command (complete / fail / throwError) for its own job (issue #509).

    Recorded *before* the send: from that moment the outcome is either applied or
    unknown, and in both cases the worker must skip its automatic complete (handler
    returns) and its automatic fail (handler raises) for this activation."""
    if job_key == object.__getattribute__(scoped, "_job_key"):
        object.__getattribute__(scoped, "_ack").value = True


async def _scoped_send(
    scoped: object, command: str, job_key: object, send: Callable[[], Awaitable[object]]
) -> object:
    sender: (
        Callable[[str, Callable[[], Awaitable[object]]], Awaitable[object]] | None
    ) = object.__getattribute__(scoped, "_send_command")
    if sender is None or job_key != object.__getattribute__(scoped, "_job_key"):
        return await send()
    return await sender(command, send)


def _scoped_send_sync(
    scoped: object, command: str, job_key: object, send: Callable[[], object]
) -> object:
    sender = object.__getattribute__(scoped, "_send_command")
    if sender is None or job_key != object.__getattribute__(scoped, "_job_key"):
        return send()
    return sender(command, send)


class _JobScopedAsyncClient:
    """Wraps ``CamundaAsyncClient`` to detect when a job has been explicitly
    completed, failed, or errored by the handler \u2014 suppressing the worker's
    automatic completion for that job."""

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
    ) -> None:
        object.__setattr__(self, "_inner", client)
        # Routes this job's own commands through the worker's job-command retry rule.
        object.__setattr__(self, "_send_command", send_command)
        object.__setattr__(self, "_job_key", job_key)
        object.__setattr__(self, "_ack", ack)
        object.__setattr__(self, "_lease_token", lease_token)
        object.__setattr__(self, "__wrapped__", client)

    def __getattr__(self, name: str) -> Any:
        return getattr(object.__getattribute__(self, "_inner"), name)

    def _fence(
        self,
        job_key: Any,
        kwargs: dict[str, Any],
        body_factory: Callable[[], Any] | None = None,
    ) -> dict[str, Any]:
        if job_key != object.__getattribute__(self, "_job_key"):
            return kwargs
        return _with_lease_token(
            kwargs, object.__getattribute__(self, "_lease_token"), body_factory
        )

    async def complete_job(self, job_key: Any, **kwargs: Any) -> Any:
        kwargs = self._fence(job_key, kwargs, JobCompletionRequest)
        _record_terminal_command(self, job_key)
        try:
            result = await _scoped_send(
                self,
                "complete_job",
                job_key,
                lambda: object.__getattribute__(self, "_inner").complete_job(
                    job_key, **kwargs
                ),
            )
        except BaseException as exc:  # incl. cancellation mid-send: outcome unknown
            _note_handler_command_error(self, job_key, exc)
            raise
        return result

    async def fail_job(self, job_key: Any, **kwargs: Any) -> Any:
        kwargs = self._fence(job_key, kwargs, JobFailRequest)
        _record_terminal_command(self, job_key)
        try:
            result = await _scoped_send(
                self,
                "fail_job",
                job_key,
                lambda: object.__getattribute__(self, "_inner").fail_job(
                    job_key, **kwargs
                ),
            )
        except BaseException as exc:  # incl. cancellation mid-send: outcome unknown
            _note_handler_command_error(self, job_key, exc)
            raise
        return result

    async def throw_job_error(self, job_key: Any, **kwargs: Any) -> Any:
        kwargs = self._fence(job_key, kwargs)
        _record_terminal_command(self, job_key)
        try:
            result = await _scoped_send(
                self,
                "throw_job_error",
                job_key,
                lambda: object.__getattribute__(self, "_inner").throw_job_error(
                    job_key, **kwargs
                ),
            )
        except BaseException as exc:  # incl. cancellation mid-send: outcome unknown
            _note_handler_command_error(self, job_key, exc)
            raise
        return result


class _JobScopedSyncClient:
    """Sync equivalent of :class:`_JobScopedAsyncClient` for thread-strategy handlers."""

    def __init__(
        self,
        client: "CamundaClient",
        job_key: str,
        ack: _AckFlag,
        lease_token: str | None = None,
        send_command: Callable[[str, Callable[[], object]], object] | None = None,
    ) -> None:
        object.__setattr__(self, "_inner", client)
        # Routes this job's own commands through the worker's job-command retry rule.
        object.__setattr__(self, "_send_command", send_command)
        object.__setattr__(self, "_job_key", job_key)
        object.__setattr__(self, "_ack", ack)
        object.__setattr__(self, "_lease_token", lease_token)
        object.__setattr__(self, "__wrapped__", client)

    def __getattr__(self, name: str) -> Any:
        return getattr(object.__getattribute__(self, "_inner"), name)

    def _fence(
        self,
        job_key: Any,
        kwargs: dict[str, Any],
        body_factory: Callable[[], Any] | None = None,
    ) -> dict[str, Any]:
        if job_key != object.__getattribute__(self, "_job_key"):
            return kwargs
        return _with_lease_token(
            kwargs, object.__getattribute__(self, "_lease_token"), body_factory
        )

    def complete_job(self, job_key: Any, **kwargs: Any) -> Any:
        kwargs = self._fence(job_key, kwargs, JobCompletionRequest)
        _record_terminal_command(self, job_key)
        try:
            result = _scoped_send_sync(
                self,
                "complete_job",
                job_key,
                lambda: object.__getattribute__(self, "_inner").complete_job(
                    job_key, **kwargs
                ),
            )
        except BaseException as exc:  # incl. cancellation mid-send: outcome unknown
            _note_handler_command_error(self, job_key, exc)
            raise
        return result

    def fail_job(self, job_key: Any, **kwargs: Any) -> Any:
        kwargs = self._fence(job_key, kwargs, JobFailRequest)
        _record_terminal_command(self, job_key)
        try:
            result = _scoped_send_sync(
                self,
                "fail_job",
                job_key,
                lambda: object.__getattribute__(self, "_inner").fail_job(
                    job_key, **kwargs
                ),
            )
        except BaseException as exc:  # incl. cancellation mid-send: outcome unknown
            _note_handler_command_error(self, job_key, exc)
            raise
        return result

    def throw_job_error(self, job_key: Any, **kwargs: Any) -> Any:
        kwargs = self._fence(job_key, kwargs)
        _record_terminal_command(self, job_key)
        try:
            result = _scoped_send_sync(
                self,
                "throw_job_error",
                job_key,
                lambda: object.__getattribute__(self, "_inner").throw_job_error(
                    job_key, **kwargs
                ),
            )
        except BaseException as exc:  # incl. cancellation mid-send: outcome unknown
            _note_handler_command_error(self, job_key, exc)
            raise
        return result


def _execute_task_isolated(
    callback: JobHandler, job_context: JobContext
) -> JobAction | None:
    """
    Universal wrapper to execute a job in an isolated context (Thread or Process).
    Handles both sync and async callbacks by creating a fresh event loop for async code.
    Returns the result action to be executed by the main loop.
    """
    try:
        # Unwrap partials to find the real function for inspection
        actual_func = callback
        while isinstance(actual_func, functools.partial):
            actual_func = actual_func.func

        result = None
        if inspect.iscoroutinefunction(actual_func):
            # Async callback in isolated context: needs a fresh loop
            async_callback = cast(AsyncJobHandler, callback)
            result = asyncio.run(async_callback(job_context))
        else:
            # Sync callback: run directly
            sync_callback = cast(SyncJobHandler, callback)
            result = sync_callback(job_context)

        # If we got here, the job completed successfully
        return ("complete", result)

    except JobError as e:
        return ("error", (e.error_code, e.message, e.variables))
    except JobFailure as e:
        return ("fail", (e.message, e.retries, e.retry_back_off, e.variables))
    except Exception as e:
        # Catch-all for other exceptions -> Fail job, unless the handler's own terminal
        # job command raised it (that command may have landed).
        return _handler_exception_action(e, job_context.job_key)


def _retrieve_task_exception(task: "asyncio.Task[Any]") -> None:
    """Done callback: mark a task's exception as retrieved (best effort)."""
    if not task.cancelled():
        task.exception()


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
    ):
        # Apply hardcoded defaults for any remaining None sentinels.
        # (env-var defaults are already applied by create_job_worker via
        # resolve_worker_config; this is the last fallback.)
        if config.job_timeout_milliseconds is None:
            raise ValueError(
                "job_timeout_milliseconds is required: set it on WorkerConfig "
                "or via CAMUNDA_WORKER_TIMEOUT environment variable."
            )
        resolved = _ResolvedWorkerConfig(
            job_type=config.job_type,
            job_timeout_milliseconds=config.job_timeout_milliseconds,
            request_timeout_milliseconds=config.request_timeout_milliseconds
            if config.request_timeout_milliseconds is not None
            else 0,
            max_concurrent_jobs=config.max_concurrent_jobs
            if config.max_concurrent_jobs is not None
            else 10,
            fetch_variables=config.fetch_variables,
            worker_name=config.worker_name
            if config.worker_name is not None
            else "camunda-python-sdk-worker",
            with_lease=config.with_lease,
            job_command_retry_unfenced_fail_and_error=(
                config.job_command_retry_unfenced_fail_and_error
                if config.job_command_retry_unfenced_fail_and_error is not None
                else DEFAULT_UNFENCED_FAIL_AND_ERROR_RETRY
            ),
            job_command_retry_lease_margin_ms=(
                config.job_command_retry_lease_margin_ms
                if config.job_command_retry_lease_margin_ms is not None
                else DEFAULT_JOB_COMMAND_RETRY_LEASE_MARGIN_MS
            ),
            tenant_ids=config.tenant_ids,
            tenant_filter=_parse_tenant_filter(config.tenant_filter),
        )
        if resolved.job_command_retry_unfenced_fail_and_error not in (
            "off",
            "within-lease",
        ):
            raise ValueError(
                "job_command_retry_unfenced_fail_and_error must be 'off' or 'within-lease', "
                f"got {resolved.job_command_retry_unfenced_fail_and_error!r}"
            )
        if resolved.job_command_retry_lease_margin_ms < 0:
            raise ValueError("job_command_retry_lease_margin_ms must be >= 0")

        self.callback = callback
        self.config = resolved
        self.client = client
        # Resolved once rather than read off the client per poll, so the worker's cadence
        # is injectable independently of how it got its client.
        self._clock: Clock = clock if clock is not None else client.clock
        self._random: RandomSource = random if random is not None else client.random
        # One retry layer for job commands (issue #612): the worker's own, bounded by the
        # same total-attempt budget as every other call (CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS).
        # The client sends job commands without retrying them itself.
        self._job_command_max_attempts = resolve_max_attempts(
            getattr(
                getattr(client, "configuration", None),
                "CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS",
                None,
            )
        )
        # Consecutive activation (poll) errors, for the activation error backoff.
        self._activation_errors = 0
        # Auth rejection (401/403) backoff for activation (issue #706): the contract
        # kernel's auth machine, with the Ada defaults (base 2 s, x2, cap 60 s).
        self._auth: kernel.AuthBackoffState = kernel.make_auth_backoff(
            self._auth_backoff_base_ms, self._auth_backoff_cap_ms
        )
        self._execution_strategy_override = execution_strategy
        self._startup_jitter_max_seconds = startup_jitter_max_seconds

        # Bind logger with context
        base_logger = logger if logger is not None else create_logger()
        self.logger = base_logger.bind(
            sdk="camunda_orchestration_sdk",
            worker=resolved.worker_name,
            job_type=resolved.job_type,
        )

        # Execution strategy detection
        self._strategy = self._determine_strategy()
        self._validate_strategy()

        # Sync client for thread strategy — created lazily on first job
        self._sync_client: "CamundaClient | None" = None

        # Resource pools — allocated lazily on first access so workers that
        # never use a given strategy don't pay its cost (see issue #148).
        # ProcessPoolExecutor in particular opens self-pipe FDs eagerly and
        # forks worker interpreters on first submit; we should only ever pay
        # that price if the worker actually runs jobs in the process strategy.
        self._thread_pool: ThreadPoolExecutor | None = None
        self._process_pool: ProcessPoolExecutor | None = None

        if resolved.max_concurrent_jobs < 1:
            # Zero capacity would activate jobs whose handler can never run.
            raise ValueError(
                f"max_concurrent_jobs must be >= 1, got {resolved.max_concurrent_jobs}"
            )

        # Semaphore to limit concurrent executions
        self.semaphore = asyncio.Semaphore(resolved.max_concurrent_jobs)

        self.running = False
        self.polling_task = None

        self.lock = threading.Lock()
        # Activation slots (activated, not yet settled jobs) against max_concurrent_jobs.
        # Mutated only through the contract kernel (issue #517). The handler semaphore above
        # is an independent bound and is never subtracted from these slots again.
        self._slots: kernel.SlotState = kernel.make_slot_state(
            min(resolved.max_concurrent_jobs, kernel.SLOT_COUNT_LAST)
        )

        # In-flight job tasks spawned by poll_loop. Tracked so stop()/
        # aclose() can cancel them deterministically before tearing down
        # the pools they're awaiting (issue #151). Without tracking, an
        # outstanding _execute_job that hits run_in_executor right after
        # close() would raise "cannot schedule new futures after shutdown"
        # or, post-#150, the use-after-close guard on the pool property.
        self._inflight_tasks: set[asyncio.Task[Any]] = set()

        # Set in close() under self.lock so concurrent close() calls are
        # idempotent and a single source-of-truth gates use-after-close in
        # the lazy property accessors. Without this, a close() racing a
        # property access could shut a pool down a microsecond before the
        # property creates a brand-new one — silently leaking the new one.
        self._closed = False

        # Dedicated event loop for async user code — also lazy. Each
        # asyncio.new_event_loop() opens a self-pipe (2 FDs), so we only
        # spin one up if something actually requests it.
        self._worker_loop: asyncio.AbstractEventLoop | None = None
        self._worker_thread: threading.Thread | None = None
        # Set by _run_worker_loop once asyncio.set_event_loop() has run
        # and the thread is about to enter run_forever(). close() waits
        # on this before stopping the loop, otherwise a close() that
        # races startup observes is_running()==False, never schedules
        # the stop callback, and leaks the loop + self-pipe FDs.
        self._worker_loop_started = threading.Event()

        self.logger.info(f"Using execution strategy: {self._strategy}")

    @property
    def thread_pool(self) -> ThreadPoolExecutor:
        # Double-checked locking: pool initialization must be one-shot even
        # under concurrent access (e.g. poll_loop spawning many _execute_job
        # tasks that all hit the property at once, or a sync caller racing
        # with an async caller). Without the lock two callers could both see
        # None, create separate executors, and leak the overwritten one.
        # _closed is checked under the lock so a property access that
        # races close() can't create a brand-new pool after teardown.
        if self._thread_pool is None:
            with self.lock:
                if self._closed:
                    raise RuntimeError("JobWorker is closed")
                if self._thread_pool is None:
                    self._thread_pool = ThreadPoolExecutor(
                        max_workers=self.config.max_concurrent_jobs
                    )
        return self._thread_pool

    @property
    def process_pool(self) -> ProcessPoolExecutor:
        if self._process_pool is None:
            with self.lock:
                if self._closed:
                    raise RuntimeError("JobWorker is closed")
                if self._process_pool is None:
                    self._process_pool = ProcessPoolExecutor(
                        max_workers=self.config.max_concurrent_jobs
                    )
        return self._process_pool

    @property
    def worker_loop(self) -> asyncio.AbstractEventLoop:
        if self._worker_loop is None:
            with self.lock:
                if self._closed:
                    raise RuntimeError("JobWorker is closed")
                if self._worker_loop is None:
                    loop = asyncio.new_event_loop()
                    thread = threading.Thread(target=self._run_worker_loop, daemon=True)
                    # Assign both before start() so _run_worker_loop never
                    # observes a partially initialized state.
                    self._worker_loop = loop
                    self._worker_thread = thread
                    thread.start()
        return self._worker_loop

    def _run_worker_loop(self):
        """Runs the dedicated event loop for async user code"""
        assert self._worker_loop is not None  # noqa: S101 — internal invariant on a loop we just created
        asyncio.set_event_loop(self._worker_loop)
        # Signal that the loop is fully owned by this thread and about to
        # start running. close() blocks on this so it can stop the loop
        # deterministically even if it races startup.
        self._worker_loop_started.set()
        self._worker_loop.run_forever()

    def _shutdown_pool(
        self,
        pool: ThreadPoolExecutor | ProcessPoolExecutor,
    ) -> bool:
        """Shut down an executor, avoiding self-join deadlocks.

        Returns True if the shutdown waited for tasks to finish, False if
        it had to fall back to a non-waiting shutdown because the caller
        is itself one of the pool's worker threads (where ``wait=True``
        would try to join the calling thread and raise RuntimeError).

        We catch RuntimeError rather than inspecting ``pool._threads``
        because the latter is unreliable across CPython versions
        (e.g. Python 3.13 may report an empty ``_threads`` set inside
        a running task).
        """
        try:
            pool.shutdown(wait=True, cancel_futures=True)
            return True
        except RuntimeError as exc:
            self.logger.warning(
                f"Pool shutdown(wait=True) raised {exc!r}; "
                "falling back to wait=False to avoid self-join deadlock. "
                "This typically means close()/stop() was called from "
                "within a pool worker thread (e.g. a sync job callback)."
            )
            pool.shutdown(wait=False, cancel_futures=True)
            return False

    def close(self) -> None:
        """Release any resources this worker lazily allocated.

        Safe to call multiple times and from multiple threads concurrently.
        Use as a context manager (``with JobWorker(...) as worker:``) or in
        a pytest fixture teardown to avoid leaking file descriptors across
        many short-lived worker instances (see issue #148).

        Blocks until pools have finished shutdown so file descriptors and
        worker processes are reliably released before the references are
        cleared. If invoked from inside a pool worker thread, falls back
        to a non-waiting shutdown for that pool to avoid a self-join
        deadlock. If invoked from the worker loop thread, skips joining
        the worker thread (same self-join hazard).

        After ``close()`` returns, accessing ``thread_pool``,
        ``process_pool``, or ``worker_loop`` raises ``RuntimeError``;
        a closed JobWorker cannot be reused.
        """
        # Atomically claim ownership of the teardown. A second concurrent
        # close() observes _closed=True and returns — without this guard,
        # two callers could each call self._worker_loop.close() and the
        # second would raise / leak the self-pipe FDs.
        with self.lock:
            if self._closed:
                return
            self._closed = True
            # Snapshot + null out under the lock so any racing property
            # accessor sees _closed and raises rather than handing back a
            # reference we're about to shut down.
            thread_pool = self._thread_pool
            process_pool = self._process_pool
            worker_loop = self._worker_loop
            worker_thread = self._worker_thread
            self._thread_pool = None
            self._process_pool = None

        # Heavy/blocking work happens outside the lock so lazy-init
        # callers don't block on a multi-second pool shutdown.
        if thread_pool is not None:
            self._shutdown_pool(thread_pool)
        if process_pool is not None:
            self._shutdown_pool(process_pool)

        if worker_loop is None:
            return

        # Wait for the loop thread to actually enter run_forever() before
        # trying to stop it. Without this, a close() that races startup
        # would never schedule the stop callback and would leak the loop.
        if not self._worker_loop_started.wait(timeout=1.0):
            self.logger.warning(
                "Worker loop thread did not start within timeout; "
                "leaving loop reference in place to avoid hiding the leak."
            )
            # Restore the references so a later operator inspection can
            # still find the leaked loop.
            with self.lock:
                self._worker_loop = worker_loop
                self._worker_thread = worker_thread
            return

        # call_soon_threadsafe is safe regardless of is_running(): the
        # callback is queued and processed once the loop runs. We've
        # already confirmed the loop has entered run_forever via the
        # started event.
        try:
            worker_loop.call_soon_threadsafe(worker_loop.stop)
        except RuntimeError as exc:
            # Loop was already closed by another caller; treat as
            # already-stopped.
            self.logger.debug(f"Worker loop already closed: {exc!r}")

        # Skip join() if close() was invoked from the worker thread itself
        # (e.g. an async callback running on worker_loop called
        # worker.close()). Joining the current thread would raise
        # RuntimeError — mirror of the pool self-join hazard.
        current = threading.current_thread()
        if (
            worker_thread is not None
            and worker_thread is not current
            and worker_thread.is_alive()
        ):
            worker_thread.join(timeout=1.0)

        thread_stopped = (
            worker_thread is None
            or worker_thread is current
            or not worker_thread.is_alive()
        )
        if thread_stopped:
            try:
                worker_loop.close()
            except Exception as exc:
                self.logger.warning(f"Failed to close worker event loop: {exc!r}")
                # Don't clear the started-event flag — the loop may still
                # be live and the reference is gone, so log and move on.
            finally:
                with self.lock:
                    self._worker_loop = None
                    self._worker_thread = None
                    self._worker_loop_started.clear()
        else:
            self.logger.warning(
                "Worker loop thread did not stop within timeout; "
                "leaving loop reference in place to avoid hiding the leak."
            )
            with self.lock:
                self._worker_loop = worker_loop
                self._worker_thread = worker_thread

    def __enter__(self) -> "JobWorker":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    async def __aenter__(self) -> "JobWorker":
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()

    def _determine_strategy(self) -> _EFFECTIVE_EXECUTION_STRATEGY:
        """Determine execution strategy from explicit override or callback type."""
        # User explicitly configured?
        if self._execution_strategy_override != "auto":
            return self._execution_strategy_override

        # Unwrap partials to check the actual function
        actual_func = self.callback
        while isinstance(actual_func, functools.partial):
            actual_func = actual_func.func

        # Auto-detect based on function signature
        if inspect.iscoroutinefunction(actual_func):
            return "async"

        # Default to thread for sync functions (safe for most I/O work)
        return "thread"

    def _validate_strategy(self):
        """Ensure the strategy matches the callback type"""
        # Validation relaxed to allow dynamic exploration.
        pass

    def _get_sync_client(self) -> "CamundaClient":
        """Lazily create a sync CamundaClient for thread strategy handlers."""
        # Double-checked locking — same defect class as the thread/process
        # pool lazy init. Without the lock, two _execute_job calls in the
        # thread strategy can both observe None, both construct a
        # CamundaClient, and leak the overwritten one (along with its
        # httpx connection pool / FDs).
        if self._sync_client is None:
            with self.lock:
                if self._sync_client is None:
                    from camunda_orchestration_sdk import CamundaClient as _SyncClient
                    from camunda_orchestration_sdk.runtime.configuration_resolver import (
                        CamundaSdkConfigPartial,
                    )

                    self._sync_client = _SyncClient(
                        configuration=cast(
                            CamundaSdkConfigPartial,
                            self.client.configuration.model_dump(),
                        ),
                        clock=self._clock,
                        random=self._random,
                    )
        return self._sync_client

    @property
    def active_jobs(self) -> int:
        """Activation slots held: activated jobs not yet settled."""
        return self._slots.in_flight

    @active_jobs.setter
    def active_jobs(self, value: int) -> None:
        # Kept for callers that reset the count; goes through the kernel all the same.
        _, slots = kernel.release_slots(self._slots, self._slots.in_flight)
        _, self._slots = kernel.reserve_slots(slots, max(0, value))

    def _decrement_active_jobs(self):
        with self.lock:
            _, self._slots = kernel.release_slots(self._slots, 1)
            self.logger.trace(f"Active jobs: {self.active_jobs}")

    def start(self):
        if not self.running:
            self.running = True
            if self._startup_jitter_max_seconds > 0:
                jitter = self._random.next() * self._startup_jitter_max_seconds
                self.logger.info(
                    f"Worker '{self.config.worker_name}' delaying start by {jitter:.2f}s (jitter)"
                )
                self.polling_task = asyncio.create_task(self._start_with_jitter(jitter))
            else:
                self.polling_task = asyncio.create_task(self.poll_loop())
            self.logger.info(
                f"Worker '{self.config.worker_name}' started for type '{self.config.job_type}'"
            )

    async def _start_with_jitter(self, jitter: float):
        await self._clock.sleep(jitter)
        await self.poll_loop()

    def stop(self):
        if self.running:
            self.running = False
            if self.polling_task:
                self.polling_task.cancel()

            # Cancel in-flight job tasks before tearing down the pools/
            # loop they may be awaiting. Cancellation is synchronous;
            # actual propagation happens on the next event-loop tick, so
            # async callers should prefer aclose() to also *await* the
            # cancellations before close() blocks on pool shutdown.
            for task in list(self._inflight_tasks):
                task.cancel()

            # Release all lazily allocated resources (pools, worker loop).
            # close() is idempotent and a no-op for anything that was never
            # allocated.
            self.close()

            self.logger.info(f"Worker '{self.config.worker_name}' stopped")

    async def aclose(self) -> None:
        """Async-aware teardown.

        Cancels any in-flight job tasks and awaits their cancellation
        (bounded by a timeout) before delegating to the synchronous
        ``close()``. Prefer this over ``stop()``/``close()`` from inside
        a running event loop — it gives cancelled tasks a chance to
        propagate before the pools they depend on are shut down, which
        prevents 'cannot schedule new futures after shutdown' (and the
        post-#150 'JobWorker is closed') errors from surfacing as task
        exceptions.
        """
        # Match stop()'s behaviour: flip running, cancel polling task.
        self.running = False
        polling_task = self.polling_task
        if polling_task is not None and not polling_task.done():
            polling_task.cancel()
            # asyncio.wait() never raises because the *awaited* task was
            # cancelled or failed; it raises CancelledError only when the
            # *current* task (aclose itself) is cancelled by its caller.
            # That separates the polling task's expected cancellation from
            # a caller cancellation on every supported Python, including
            # 3.10, which lacks Task.cancelling() (#391). A caller
            # cancellation propagates and skips the rest of the teardown.
            try:
                await asyncio.wait({polling_task})
            except asyncio.CancelledError:
                # The caller gave up while the polling task is still
                # stopping. Make sure a later cleanup failure is still
                # retrieved so asyncio does not log "Task exception was
                # never retrieved", then propagate the cancellation.
                polling_task.add_done_callback(_retrieve_task_exception)
                raise
            if not polling_task.cancelled():
                # Best-effort shutdown: retrieve (and drop) any error from
                # the polling task so asyncio does not log it as
                # "never retrieved".
                polling_task.exception()

        tasks = list(self._inflight_tasks)
        for task in tasks:
            task.cancel()
        if tasks:
            # Bounded wait so a misbehaving callback can't hang teardown.
            # We don't need the `done` set — only `pending` tells us
            # whether anything outlived the timeout.
            _, pending = await asyncio.wait(tasks, timeout=5.0)
            if pending:
                self.logger.warning(
                    f"{len(pending)} in-flight job task(s) did not cancel "
                    "within the aclose() timeout; proceeding with pool "
                    "shutdown — they may surface 'cannot schedule new "
                    "futures' errors."
                )

        self.close()
        self.logger.info("Worker closed (async)")

    async def poll_loop(self):
        """Background polling loop - always async"""
        while self.running:
            # While an auth window is open, only one probe per window may go out: a
            # transient failure on the probe must not shorten the window (contract
            # trace transient-error-during-auth-backoff).
            auth_wait = self._auth_probe_wait_s()
            if auth_wait > 0:
                await self._clock.sleep(auth_wait)
                continue
            try:
                # Non-blocking HTTP poll using httpx
                jobs = await self._poll_for_jobs()

                # Spawn tasks for each job and track their handles so
                # stop()/aclose() can cancel them before tearing down the
                # pools they're awaiting (issue #151).
                if jobs:
                    for job in jobs:
                        task = asyncio.create_task(self._execute_job(job))
                        self._inflight_tasks.add(task)
                        task.add_done_callback(self._inflight_tasks.discard)

            except asyncio.CancelledError:
                break
            except LeaseNotHonoredError:
                # Not a transient polling error: this server will never return a token, so
                # retrying just loses every activated batch to its timeout on a loop. Clear
                # the running flag before re-raising, or lifecycle code would report a live
                # worker whose polling task has already terminated and start() would no-op.
                self.running = False
                self.logger.error(
                    "Stopping worker: lease requested but the server returned no lease token"
                )
                raise
            except MissingRequiredFieldError as e:
                # A contract violation (usually version skew) recurs on every poll; retrying
                # would only lose each activated batch to its timeout, as with the lease above.
                self.running = False
                self.logger.error(f"Stopping worker: {e}")
                raise
            except Exception as e:
                if _auth_status(e) is not None:
                    delay = self._auth_rejected_s()
                    self.logger.error(
                        f"Activation rejected by authorization ({e}); "
                        f"retrying activation in {delay:.2f}s"
                    )
                    await self._clock.sleep(delay)
                    continue
                self._activation_errors += 1
                delay = self._activation_backoff_s(self._activation_errors)
                self.logger.error(
                    f"Error polling: {e}; retrying activation in {delay:.2f}s"
                )
                await self._clock.sleep(delay)
                continue

            # A successful poll resets the activation error backoff. The next long poll
            # follows at once: the server holds it open until jobs arrive.
            self._activation_errors = 0
            self._auth_request_ok()
            if jobs:
                await self._clock.sleep(0)  # yield, then poll for more at once
            else:
                # Empty poll (long poll expired) or every slot held: pause briefly so a
                # server that answers at once, or a full worker, does not spin.
                await self._clock.sleep(self._idle_poll_wait_s)

    # Activation error backoff (issue #612): base 2 s, x2 per consecutive error, cap 60 s,
    # equal jitter (each wait uniform in [d/2, d]), reset after a successful poll.
    _activation_backoff_base_ms: int = 2000
    _activation_backoff_max_ms: int = 60_000
    # Auth rejection backoff (issue #706): Ada defaults auth.backoffBaseMs/backoffCapMs.
    _auth_backoff_base_ms: int = 2000
    _auth_backoff_cap_ms: int = 60_000
    # Wait before the next poll after an empty poll or while every slot is held.
    _idle_poll_wait_s: float = 0.1

    def _now_ms(self) -> int:
        return round(self._clock.now() * 1000)

    def _auth_rejected_s(self) -> float:
        """Record a 401/403 in the kernel auth machine; return the wait before the next probe."""
        out, self._auth = kernel.auth_step(self._auth, "rejected", self._now_ms())
        return out.wait_ms / 1000.0

    def _auth_probe_wait_s(self) -> float:
        """Ask the kernel auth machine for a probe; return 0 if allowed, else the wait."""
        out, self._auth = kernel.auth_step(self._auth, "probe", self._now_ms())
        if out.probe_allowed:
            return 0.0
        return max(out.wait_ms, 1) / 1000.0

    def _auth_request_ok(self) -> None:
        out, self._auth = kernel.auth_step(self._auth, "requestOk", self._now_ms())
        if out.log_recovered:
            self.logger.info("Activation authorization recovered")

    def _activation_backoff_s(self, consecutive_errors: int) -> float:
        delay_ms = kernel.retry_delay_ms(
            max(1, consecutive_errors),
            self._activation_backoff_base_ms,
            self._activation_backoff_max_ms,
        )
        return (delay_ms / 1000.0) * (0.5 + 0.5 * self._random.next())

    async def _poll_for_jobs(self):
        """SDK's async HTTP polling logic"""
        with self.lock:
            # The batch size is the kernel's: min(capacity - inFlight, permitted).
            capacity = kernel.requested_batch_size(self._slots, self._slots.capacity)
        if capacity <= 0:
            self.logger.trace("Max concurrent jobs reached, skipping poll")
            empty_jobs: list[ActivatedJobResult] = []
            return empty_jobs

        self.logger.debug(
            f"Polling for jobs of type {self.config.job_type} (capacity: {capacity} | request_timeout: {self.config.request_timeout_milliseconds})..."
        )
        jobsResult = await self.client.activate_jobs(
            data=JobActivationRequest(
                type_=self.config.job_type,
                timeout=self.config.job_timeout_milliseconds,
                max_jobs_to_activate=capacity,
                request_timeout=self.config.request_timeout_milliseconds,  # 0 means that the server will use its default timeout
                fetch_variable=self.config.fetch_variables
                if self.config.fetch_variables is not None
                else UNSET,
                worker=self.config.worker_name,
                with_lease=True if self.config.with_lease else UNSET,
                # Unset or empty: activate_jobs injects the client's default tenants,
                # except with the ASSIGNED filter.
                tenant_ids=self.config.tenant_ids if self.config.tenant_ids else UNSET,
                tenant_filter=self.config.tenant_filter
                if self.config.tenant_filter is not None
                else UNSET,
            )
        )
        # A lease requested but not returned means the server does not support leases, so
        # every fenced command would go out unfenced. Reject the whole poll rather than hand
        # the handler an unfenced job.
        for job in jobsResult.jobs:
            require_lease_presence(
                self.config.with_lease,
                str(job.job_key),
                _lease_token_value(job),
            )
        self.logger.trace(f"Received {len(jobsResult.jobs)}")
        self.logger.trace(f"Jobs received: {[job.job_key for job in jobsResult.jobs]}")
        if jobsResult.jobs:
            with self.lock:
                _, self._slots = kernel.reserve_slots(self._slots, len(jobsResult.jobs))
        return jobsResult.jobs  # Return list of jobs

    # Retry budget for job commands (see the policy table at the top of this module).
    # Class attributes so tests can shrink the backoff.
    _job_command_max_attempts: int = DEFAULT_HTTP_RETRY_MAX_ATTEMPTS
    _job_command_backoff_base_s: float = 0.2
    _job_command_backoff_max_s: float = 5.0

    def _job_command_run(
        self,
        command: str,
        job_key: object,
        lease_token: str | None,
        deadline_ms: int | None,
    ) -> "_JobCommandRetryRun":
        return _JobCommandRetryRun(self, command, job_key, lease_token, deadline_ms)

    async def _send_job_command(
        self,
        command: str,
        job_key: object,
        send: Callable[[], Awaitable[object]],
        *,
        lease_token: str | None = None,
        deadline_ms: int | None = None,
    ) -> object:
        """Send a job command under the job-command retry rule (issue #501).

        Returns normally when the command was applied, or when a retry finds it already
        settled (404, or 409 on a leased command). Raises a :class:`JobCommandError`
        otherwise; the caller never answers one with ``fail_job``.
        """
        run = self._job_command_run(command, job_key, lease_token, deadline_ms)
        while True:
            run.before_send()
            try:
                budget_s = run.admission_budget_s()
                if budget_s is None:
                    return await send()
                # A lease-gated retry must not queue for pool capacity past the cutoff.
                with admission_deadline(budget_s, clock=self._clock):
                    return await send()
            except Exception as exc:
                delay = run.after_error(exc)
                if delay is None:
                    return None
                await self._clock.sleep(delay)

    def _send_job_command_sync(
        self,
        command: str,
        job_key: object,
        send: Callable[[], object],
        *,
        lease_token: str | None = None,
        deadline_ms: int | None = None,
    ) -> object:
        """Blocking twin of :meth:`_send_job_command` for thread-strategy handlers."""
        run = self._job_command_run(command, job_key, lease_token, deadline_ms)
        while True:
            run.before_send()
            try:
                return send()
            except Exception as exc:
                delay = run.after_error(exc)
                if delay is None:
                    return None
                self._clock.sleep_sync(delay)

    async def _execute_job(self, job_item: ActivatedJobResult):
        """Execute a single job with appropriate strategy"""

        # Create context with a job-scoped child logger
        job_logger = self.logger.bind(job_key=str(job_item.job_key))
        job_context: JobContext
        ack_flag = _AckFlag()
        # A leased job's token must ride every fenced command, including ones a connected
        # handler issues itself through job.client.
        lease_token = _lease_token_value(job_item)
        if self._strategy == "async":
            wrapped_client = _JobScopedAsyncClient(
                self.client,
                job_item.job_key,
                ack_flag,
                lease_token,
                lambda command, send: self._send_job_command(
                    command,
                    job_item.job_key,
                    send,
                    lease_token=lease_token,
                    deadline_ms=_job_deadline_ms(job_item),
                ),
            )
            job_context = ConnectedJobContext.create(
                job_item, client=wrapped_client, clock=self._clock, logger=job_logger
            )
        elif self._strategy == "thread":
            wrapped_sync = _JobScopedSyncClient(
                self._get_sync_client(),
                job_item.job_key,
                ack_flag,
                lease_token,
                lambda command, send: self._send_job_command_sync(
                    command,
                    job_item.job_key,
                    send,
                    lease_token=lease_token,
                    deadline_ms=_job_deadline_ms(job_item),
                ),
            )
            job_context = SyncJobContext.create(
                job_item, client=wrapped_sync, clock=self._clock, logger=job_logger
            )
        else:
            job_context = JobContext.from_job(job_item, logger=job_logger)

        # Unwrap partials to check the actual function
        actual_func = self.callback
        while isinstance(actual_func, functools.partial):
            actual_func = actual_func.func
        is_async_callback = inspect.iscoroutinefunction(actual_func)

        try:
            async with self.semaphore:  # Limit concurrent executions
                action: JobAction | None = None

                if self._strategy == "async":
                    # Run on the current event loop (same loop as the httpx client)
                    # so that job.client API calls work without cross-loop errors.
                    try:
                        result = None
                        if is_async_callback:
                            async_callback = cast(AsyncJobHandler, self.callback)
                            result = await async_callback(job_context)
                        else:
                            # Warning: Sync callback on Async strategy blocks the loop!
                            sync_callback = cast(SyncJobHandler, self.callback)
                            result = sync_callback(job_context)
                        action = ("complete", result)
                    except JobError as e:
                        action = ("error", (e.error_code, e.message, e.variables))
                    except JobFailure as e:
                        action = (
                            "fail",
                            (e.message, e.retries, e.retry_back_off, e.variables),
                        )
                    except Exception as e:
                        action = _handler_exception_action(e, job_context.job_key)

                elif self._strategy in ["thread", "process"]:
                    # Run in Pool (Isolated)
                    pool = (
                        self.thread_pool
                        if self._strategy == "thread"
                        else self.process_pool
                    )

                    action = await asyncio.get_event_loop().run_in_executor(
                        pool, _execute_task_isolated, self.callback, job_context
                    )

                # Handle the returned action
                if action:
                    if ack_flag.value:
                        job_logger.debug(
                            f"Job {job_context.job_key}: handler already sent a terminal "
                            f"command for this job; skipping automatic {_AUTO_COMMAND_NAMES.get(action[0], action[0])}"
                        )
                    elif action[0] == "skip":
                        job_logger.warning(
                            f"Job {job_context.job_key}: handler raised an error from its own "
                            f"job command ({action[1]}); the command may have landed, so no "
                            "fail_job is sent. If it did not, the job times out and is "
                            "re-activated"
                        )
                    elif action[0] == "complete":
                        _, action_data = action
                        # Ensure data is in correct format
                        complete_data = JobCompletionRequest()
                        if isinstance(action_data, dict):
                            complete_data = JobCompletionRequest(
                                variables=JobCompletionRequestVariables.from_dict(
                                    cast("Mapping[str, Any]", action_data)
                                )
                            )
                        elif isinstance(action_data, JobCompletionRequest):
                            complete_data = action_data

                        if lease_token is not None:
                            # Copy first: a handler that returns a shared request object must
                            # not have this job's token written into it while a concurrent
                            # job is serializing the same object with its own token.
                            complete_data = copy.copy(complete_data)
                            complete_data.job_lease_token = JobLeaseToken(lease_token)

                        _complete = complete_data
                        await self._send_job_command(
                            "complete_job",
                            job_context.job_key,
                            lambda: self.client.complete_job(
                                job_key=job_context.job_key, data=_complete
                            ),
                            lease_token=lease_token,
                            deadline_ms=_job_deadline_ms(job_item),
                        )
                        self.logger.debug(f"Job completed: {job_context.job_key}")

                    elif action[0] == "fail":
                        _, (error_message, retries, retry_back_off, variables) = action
                        # Calculate retries if not provided
                        if retries is None:
                            retries = (
                                job_context.retries - 1
                                if job_context.retries > 0
                                else 0
                            )

                        fail_data = JobFailRequest(
                            error_message=error_message,
                            retries=retries,
                            retry_back_off=retry_back_off,
                        )
                        if variables is not None:
                            from camunda_orchestration_sdk.models.job_fail_request_variables import (
                                JobFailRequestVariables,
                            )

                            fail_data.variables = JobFailRequestVariables.from_dict(
                                variables
                            )

                        if lease_token is not None:
                            fail_data.job_lease_token = JobLeaseToken(lease_token)

                        await self._send_job_command(
                            "fail_job",
                            job_context.job_key,
                            lambda: self.client.fail_job(
                                job_key=job_context.job_key,
                                data=fail_data,
                            ),
                            lease_token=lease_token,
                            deadline_ms=_job_deadline_ms(job_item),
                        )
                        self.logger.info(
                            f"Job failed: {job_context.job_key} - {error_message}"
                        )

                    elif action[0] == "error":
                        _, (error_code, error_message, variables) = action
                        error_data = JobErrorRequest(
                            error_code=error_code, error_message=error_message
                        )
                        if variables is not None:
                            from camunda_orchestration_sdk.models.job_error_request_variables import (
                                JobErrorRequestVariables,
                            )

                            error_data.variables = JobErrorRequestVariables.from_dict(
                                variables
                            )

                        if lease_token is not None:
                            error_data.job_lease_token = JobLeaseToken(lease_token)

                        await self._send_job_command(
                            "throw_job_error",
                            job_context.job_key,
                            lambda: self.client.throw_job_error(
                                job_key=job_context.job_key,
                                data=error_data,
                            ),
                            lease_token=lease_token,
                            deadline_ms=_job_deadline_ms(job_item),
                        )
                        self.logger.info(
                            f"Job error thrown: {job_context.job_key} - {error_code}"
                        )

                    elif action[0] == "subprocess_error":
                        _, error_details = action
                        # This is a system error in the worker infrastructure, not the job logic
                        raise RuntimeError(f"Worker execution error: {error_details}")

        except JobCommandRetriesExhausted:
            # Never fail_job here: the engine is unreachable, so it would fail the same way.
            # The exhaustion warning was already emitted at the command boundary.
            pass
        except JobCommandOutcomeUnknown as e:
            # The command may have been applied; a follow-up fail_job could undo a success
            # or 404. Free the slot: if it was not applied, the job times out and returns.
            self.logger.warning(
                f"Job {job_item.job_key}: {e.command} outcome unknown; the job may have "
                "completed, otherwise it will time out and be re-activated"
            )
        except JobCommandJobNotFound as e:
            self.logger.warning(
                f"Job {job_item.job_key}: {e.command} failed: job not found "
                "(already completed, failed or timed out)"
            )
        except JobCommandError as e:
            # An error from the worker's own job command is never turned into fail_job.
            self.logger.error(f"Job {job_item.job_key}: {e}")
        except Exception as e:
            self.logger.error(f"System error executing job {job_item.job_key}: {e}")
            # Try to fail the job if possible
            try:
                fallback = JobFailRequest(
                    error_message=f"System error: {e!s}",
                    retries=job_item.retries - 1 if job_item.retries else 0,
                )
                # Still a fenced command: without the token the engine would accept it
                # against a superseded activation.
                if lease_token is not None:
                    fallback.job_lease_token = JobLeaseToken(lease_token)
                await self._send_job_command(
                    "fail_job",
                    job_item.job_key,
                    lambda: self.client.fail_job(
                        job_key=job_item.job_key,
                        data=fallback,
                    ),
                    lease_token=lease_token,
                    deadline_ms=_job_deadline_ms(job_item),
                )
            except JobCommandRetriesExhausted:
                pass  # warned at the command boundary
            except JobCommandOutcomeUnknown:
                self.logger.warning(
                    f"Job {job_item.job_key}: fallback fail_job outcome unknown; the job "
                    "may have failed, otherwise it will time out and be re-activated"
                )
            except JobCommandJobNotFound:
                self.logger.warning(
                    f"Job {job_item.job_key}: fallback fail_job failed: job not found "
                    "(already completed, failed or timed out)"
                )
            except Exception:  # noqa: S110 — best-effort failure reporting; original error already handled
                pass  # Best effort
        finally:
            self._decrement_active_jobs()


class _JobCommandRetryRun:
    """State of one job command under the retry rule (issue #501), shared by the async and
    blocking send loops so worker-issued and handler-issued commands follow one policy."""

    def __init__(
        self,
        worker: "JobWorker",
        command: str,
        job_key: object,
        lease_token: str | None,
        deadline_ms: int | None,
    ) -> None:
        self._worker = worker
        self.command = command
        self.job_key = job_key
        self.fenced = lease_token is not None
        self.unfenced_fail_or_error = not self.fenced and command != "complete_job"
        self.within_lease = (
            worker.config.job_command_retry_unfenced_fail_and_error == "within-lease"
        )
        # Issue #501: only an unfenced fail / throw-error retried after an unknown outcome
        # (allowed under "within-lease") stops at the job's deadline minus the margin. Every
        # other retry keeps the normal attempt budget: a fenced retry cannot act on a later
        # activation (stale token -> 409), and a complete only reports finished work.
        self.cutoff_s: float | None = None
        self.deadline_ms = deadline_ms if isinstance(deadline_ms, int) else None
        if isinstance(deadline_ms, int):
            margin = worker.config.job_command_retry_lease_margin_ms
            self.cutoff_s = (deadline_ms - margin) / 1000.0
        self.attempt = 0
        # Once any attempt had an unknown outcome the command may already have landed, and
        # that stays true whatever later attempts report: an unfenced fail/error retry is
        # then only allowed while no other worker can hold the job.
        self.uncertain: BaseException | None = None
        self.last_error: BaseException | None = None
        # Issue #701: a retry after a local pool rejection must be sent before the job's
        # deadline (seconds). Set once such a retry is scheduled; enforced before sending
        # and while the retry waits for pool admission.
        self.pool_retry_deadline_s: float | None = None

    def _retry_blocked(self, at_s: float) -> bool:
        """Whether a retry sent at ``at_s`` would fall outside the job's lease. An unfenced
        fail / throw-error after an unknown outcome needs a known deadline to retry at all."""
        if not (self.unfenced_fail_or_error and self.uncertain is not None):
            return False
        if self.cutoff_s is None:
            return True
        return at_s >= self.cutoff_s

    def _stop_at_lease(self, exc: BaseException) -> JobCommandError:
        if self.uncertain is not None:
            return JobCommandOutcomeUnknown(self.command, self.job_key, self.uncertain)
        self._worker.logger.warning(
            f"job {self.job_key}: {self.command} not retried past the job lease deadline "
            f"after {self.attempt} attempts; the job will time out and be re-activated"
        )
        return JobCommandRetriesExhausted(self.command, self.job_key, exc, self.attempt)

    def admission_budget_s(self) -> float | None:
        """Seconds left for a lease-gated retry to be admitted to the HTTP pool, or
        ``None`` when the attempt is not bound to the job's lease. An unfenced fail /
        throw-error retried after an unknown outcome must not wait for pool capacity
        past the cutoff, or it could land on a later activation of the job."""
        now = self._worker._clock.now()
        budgets: list[float] = []
        if self.pool_retry_deadline_s is not None:
            budgets.append(self.pool_retry_deadline_s - now)
        if self.unfenced_fail_or_error and self.uncertain is not None:
            budgets.append(0.0 if self.cutoff_s is None else self.cutoff_s - now)
        return min(budgets) if budgets else None

    def before_send(self) -> None:
        """Count the attempt; refuse a retry that would leave the within-lease window
        (e.g. the backoff sleep overran)."""
        self.attempt += 1
        if self.attempt > 1 and self._retry_blocked(self._worker._clock.now()):
            # attempt > 1 means an earlier attempt failed and recorded its error.
            last = self.last_error or self.uncertain or RuntimeError("no prior attempt")
            self.attempt -= 1  # this attempt is not sent
            raise self._stop_at_lease(last) from last
        if (
            self.attempt > 1
            and self.pool_retry_deadline_s is not None
            and self._worker._clock.now() >= self.pool_retry_deadline_s
        ):
            # The backoff sleep overran the job deadline after a pool rejection (#701).
            last = self.last_error or RuntimeError("no prior attempt")
            self.attempt -= 1  # this attempt is not sent
            self._worker.logger.warning(
                f"job {self.job_key}: {self.command} not retried past the job deadline "
                f"after {self.attempt} attempts; the job will time out and be re-activated"
            )
            raise JobCommandRetriesExhausted(
                self.command, self.job_key, last, self.attempt
            ) from last

    def _backoff_ms(self) -> tuple[int, int]:
        w = self._worker
        base_ms = max(1, round(w._job_command_backoff_base_s * 1000))
        return base_ms, max(base_ms, round(w._job_command_backoff_max_s * 1000))

    def _after_pool_rejection(self, exc: Exception) -> float:
        """The HTTP pool rejected this attempt locally, so it was never sent (issue #701).

        The handler's work is done, so dropping the command would let the lease expire and
        the job run again. The kernel's ``pool_rejection_step`` retries it with the contract
        backoff while the retry would be sent before the job's deadline (an unknown deadline
        never retries); otherwise this raises :class:`JobCommandRetriesExhausted`. A pending
        activation long poll holding a connection therefore cannot make a finished handler's
        command fail without being sent."""
        w = self._worker
        command, job_key, attempt = self.command, self.job_key, self.attempt
        base_ms, max_delay_ms = self._backoff_ms()
        now_ms = int(w._clock.now() * 1000)
        decision = kernel.pool_rejection_step(
            "jobCommand",
            min(max(attempt, 1), kernel.ATTEMPT_COUNT_LAST),
            now_ms,
            self.deadline_ms or 0,
            base_ms,
            max_delay_ms,
        )
        if decision.action != "retry":
            w.logger.warning(
                f"job {job_key}: {command} rejected by the full HTTP pool and not sent; no "
                f"retry fits before the job deadline after {attempt} attempts, the job will "
                "time out and be re-activated"
            )
            raise JobCommandRetriesExhausted(command, job_key, exc, attempt) from exc
        # Jitter stays in the adapter and only shortens the kernel's delay, so the retry
        # is still sent before the deadline.
        delay = decision.delay_ms / 1000.0 * (0.5 + 0.5 * w._random.next())
        if self._retry_blocked(w._clock.now() + delay):
            raise self._stop_at_lease(exc) from exc
        if self.deadline_ms is not None:
            self.pool_retry_deadline_s = self.deadline_ms / 1000.0
        w.logger.debug(
            f"{command} for job {job_key} rejected by the full HTTP pool (not sent); "
            f"retry in {delay:.2f}s"
        )
        return delay

    def after_error(self, exc: Exception) -> float | None:
        """Decide what follows a failed attempt: ``None`` = treat as settled, a float =
        back off that long and retry; otherwise raises a :class:`JobCommandError`.

        The decision is the contract kernel's ``retry_step`` (issue #517); this adapter only
        maps the exception onto its arguments, reads the clock for ``within_cutoff``, draws
        the jitter and names the exception."""
        w = self._worker
        command, job_key, attempt = self.command, self.job_key, self.attempt
        self.last_error = exc
        if is_pool_overflow(exc):
            return self._after_pool_rejection(exc)
        status, request_sent = _kernel_status(exc)
        saw_unknown = self.uncertain is not None
        if kernel.is_job_command_outcome_unknown(status, request_sent):
            self.uncertain = exc
        # The clock that produces within_cutoff stays in the adapter. It only matters when
        # the "within-lease" switch allows an unfenced fail / throw-error retry at all.
        within_cutoff = (
            self.within_lease
            and self.cutoff_s is not None
            and w._clock.now() < self.cutoff_s
        )
        max_attempts = min(w._job_command_max_attempts, kernel.ATTEMPT_COUNT_LAST)
        base_ms, max_delay_ms = self._backoff_ms()

        def decide(budget: int, at: int = attempt) -> kernel.RetryDecision:
            return kernel.retry_step(
                "jobCommand",
                min(at, kernel.ATTEMPT_COUNT_LAST),
                status,
                request_sent,
                budget,
                base_ms,
                max_delay_ms,
                command=_RETRY_COMMANDS.get(command, "complete"),
                fenced=self.fenced,
                saw_unknown=saw_unknown,
                within_cutoff=within_cutoff,
            )

        decision = decide(max_attempts)
        if decision.action == "done":
            if status == 404:
                w.logger.debug(
                    f"job {job_key}: {command} retry got 404; the first attempt landed "
                    "or the job is gone, treating as done"
                )
            else:
                w.logger.info(
                    f"job {job_key}: {command} retry rejected with {status} (stale lease "
                    "token); the job was re-activated, treating as superseded"
                )
            return None
        if decision.action == "giveUp":
            reason = decision.reason
            if reason == "notFound":
                raise JobCommandJobNotFound(command, job_key, exc) from exc
            if reason == "terminal":
                if self.uncertain is not None:
                    # An earlier attempt may have landed; this rejection may be its echo.
                    raise JobCommandOutcomeUnknown(command, job_key, exc) from exc
                raise JobCommandRejected(command, job_key, exc) from exc
            # Would one more attempt have been sent if the budget allowed it? Probe below
            # the kernel's hard cap, so a giveUp at attempt ATTEMPT_COUNT_LAST is still
            # reported as exhaustion rather than as "not retryable at all".
            probe_at = min(attempt, kernel.ATTEMPT_COUNT_LAST - 1)
            budget_spent = (
                reason == "exhausted"
                or decide(probe_at + 1, probe_at).action == "retry"
            )
            if not budget_spent:
                # Not retryable at all (e.g. an unfenced fail after an unknown outcome).
                raise JobCommandOutcomeUnknown(
                    command, job_key, self.uncertain or exc
                ) from exc
            # The single warning for exhaustion, whoever issued the command (worker or
            # handler via job.client) and whether or not the handler catches the error.
            w.logger.warning(
                f"job {job_key}: {command} outcome unknown after {attempt} attempts; "
                "the job will time out and be re-activated"
            )
            raise JobCommandRetriesExhausted(command, job_key, exc, attempt) from exc
        # Jitter stays in the adapter: the kernel's delay is the ceiling.
        delay = decision.delay_ms / 1000.0
        delay = delay * (0.5 + 0.5 * w._random.next())
        if self._retry_blocked(w._clock.now() + delay):
            # Only while no other worker can hold the job (lease deadline - margin).
            raise self._stop_at_lease(exc) from exc
        w.logger.debug(
            f"{command} for job {job_key} failed ({classify_job_command_error(exc)}: "
            f"{exc!r}); retry {attempt}/{w._job_command_max_attempts - 1} in {delay:.2f}s"
        )
        return delay
