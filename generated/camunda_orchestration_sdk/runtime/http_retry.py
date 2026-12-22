"""Retry of ordinary (non job-command) calls that the server did NOT apply (issue #612).

Ordinary calls are retried within ``CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS`` total attempts
when the failure proves the request was not applied:

* 429 or 503 (any body), or 500 ``RESOURCE_EXHAUSTED`` (backpressure);
* a connect failure before the request was sent.

An outcome that may have been applied (500 / 502 / 504, read timeout, reset after send)
is NOT retried by default: ``create_process_instance`` re-sent after a 504 may create
a second instance, because the first one may already exist. Retrying it is opt-in
(``CAMUNDA_SDK_RETRY_UNKNOWN_OUTCOME``, Ada ``call.retryUnknownOutcome``, default off).

Initiating calls (``create_process_instance``, ``create_deployment``, ``publish_message``,
``broadcast_signal``) fail fast on 429 / 503 (contract rows ``initiate.fail-fast`` and
``initiate.retry-backpressure``, camunda/orchestration-cluster-api-ada#99): they are sent
once and raise :class:`BackpressureError`. Retrying them within the same budget is opt-in
(``CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE``); a spent budget also raises
:class:`BackpressureError`. Deployment uploads (``create_deployment``,
``deploy_resources_from_files``) stay single-attempt even with the opt-in: their
multipart body cannot be replayed. A connect failure before send is still retried.

Job commands (``complete_job``, ``fail_job``, ``throw_job_error``) never go through this
layer: the job worker owns their retry rule, so there is exactly one retry layer per call.
"""

from __future__ import annotations

from typing import Awaitable, Callable, TypeVar

import httpx

from . import contract_kernel as kernel
from .backpressure import (
    backpressure_recorded,
    is_backpressure_error,
    mark_backpressure_recorded,
)
from .clock import Clock
from .initiation_limiter import AsyncInitiationLimiter, SyncInitiationLimiter
from .pool_admission import is_pool_overflow
from .random_source import RandomSource

T = TypeVar("T")

DEFAULT_HTTP_RETRY_MAX_ATTEMPTS = 3
"""Default total attempts (first try included) when ``CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS``
is unset."""

HTTP_RETRY_BASE_MS = 100
HTTP_RETRY_MAX_DELAY_MS = 2000

_PRE_SEND_TRANSPORT_ERRORS: tuple[type[BaseException], ...] = (
    httpx.ConnectError,
    httpx.ConnectTimeout,
    httpx.PoolTimeout,
)


INITIATING_METHODS: frozenset[str] = frozenset(
    {
        "create_process_instance",
        "create_deployment",
        "publish_message",
        "broadcast_signal",
    }
)
"""Initiating calls: fail fast on 429 / 503 unless the backpressure-retry opt-in is on."""


class BackpressureError(Exception):
    """An initiating call was rejected by cluster backpressure (429 / 503).

    Raised with default settings after one attempt, or after the retry budget is spent
    when ``CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE`` is on. The request was not
    applied, so it is safe to send again later. The server's error is ``__cause__``.

    Attributes:
        status_code: HTTP status of the last answer (429 or 503).
        content: The raw response body of the last answer.
        operation_id: The SDK operation (e.g. ``create_process_instance``).
        attempts: Number of HTTP attempts sent.
    """

    status_code: int
    content: bytes
    operation_id: str | None
    attempts: int

    def __init__(
        self,
        *,
        status_code: int,
        content: bytes,
        operation_id: str | None,
        attempts: int,
    ) -> None:
        self.status_code = status_code
        self.content = content
        self.operation_id = operation_id
        self.attempts = attempts
        super().__init__(
            f"{operation_id or 'call'} rejected by backpressure "
            f"(HTTP {status_code}) after {attempts} attempt(s)"
        )


def _is_backpressure_answer(exc: BaseException) -> bool:
    """A 429 / 503 answer (any body). A 500 RESOURCE_EXHAUSTED keeps the ordinary retry."""
    status = getattr(exc, "status_code", None)
    return isinstance(status, int) and kernel.is_job_command_retryable(status, True)


def _as_backpressure_error(
    exc: BaseException, operation_id: str | None, attempts: int
) -> BackpressureError:
    status = getattr(exc, "status_code", 0)
    content = getattr(exc, "content", b"")
    err = BackpressureError(
        status_code=status if isinstance(status, int) else 0,
        content=content if isinstance(content, bytes) else b"",
        operation_id=operation_id or getattr(exc, "operation_id", None),
        attempts=attempts,
    )
    if backpressure_recorded(exc):
        mark_backpressure_recorded(err)
    return err


def resolve_max_attempts(configured: object) -> int:
    """The total attempt budget from a configured value (``None`` -> the default)."""
    if isinstance(configured, bool) or not isinstance(configured, int):
        return DEFAULT_HTTP_RETRY_MAX_ATTEMPTS
    return max(1, min(configured, kernel.ATTEMPT_COUNT_LAST))


def is_not_applied(exc: BaseException) -> bool:
    """Whether a failed ordinary call was definitely NOT applied by the server."""
    if is_pool_overflow(exc):
        return False  # local admission rejection: retrying defeats FAIL_FAST / WAIT
    if isinstance(exc, Exception) and is_backpressure_error(exc):
        return True
    status = getattr(exc, "status_code", None)
    if isinstance(status, int) and kernel.is_job_command_retryable(status, True):
        return True  # 429 / 503 with any body: rejected before it was applied
    return isinstance(exc, _PRE_SEND_TRANSPORT_ERRORS)


def is_unknown_outcome(exc: BaseException) -> bool:
    """Whether a failed ordinary call may or may not have been applied by the server.

    A 5xx other than 503, or a transport error after the request was sent.
    """
    if is_pool_overflow(exc) or is_not_applied(exc):
        return False
    status = getattr(exc, "status_code", None)
    if isinstance(status, int):
        return 500 <= status < 600 and status != 503
    return isinstance(exc, httpx.TransportError)


def _next_delay_s(
    attempt: int, max_attempts: int, random: RandomSource
) -> float | None:
    """Seconds to wait before the next attempt, or ``None`` when the budget is spent."""
    # Status 429 stands for any not-applied failure: the kernel retries it within budget.
    decision = kernel.retry_step(
        "ordinary",
        attempt,
        429,
        True,
        max_attempts,
        HTTP_RETRY_BASE_MS,
        HTTP_RETRY_MAX_DELAY_MS,
    )
    if decision.action != "retry":
        return None
    delay = decision.delay_ms / 1000.0
    # Equal jitter: uniform in [d/2, d].
    return delay * (0.5 + 0.5 * random.next())


def _past_deadline(clock: Clock, delay: float, deadline: float | None) -> bool:
    """Whether the next attempt would start at or after ``deadline`` (clock seconds)."""
    return deadline is not None and clock.now() + delay >= deadline


def _raise_preserving_unknown(
    unknown: BaseException | None, final: BaseException
) -> None:
    """Re-raise an earlier unknown outcome instead of any later terminal failure.

    With ``retry_unknown_outcome`` on, a 504 followed by 429 / 503, a client error
    (409, 400, ...) or a local admission rejection must not hide that the first attempt
    may already have been applied. The later failure is chained as ``__cause__``.
    """
    if unknown is not None:
        raise unknown from final


def _call_with_retry_sync(
    invoke: Callable[[], T],
    max_attempts: int,
    clock: Clock,
    random: RandomSource,
    on_retry: Callable[[BaseException], None] | None = None,
    deadline: float | None = None,
    initiating: str | None = None,
    retry_backpressure: bool = False,
    retry_unknown_outcome: bool = False,
) -> T:
    """Call ``invoke`` until it succeeds or a not-applied failure exhausts the budget.

    The generated client methods do not use the return value: each method's ``invoke``
    stores its result in a list local to that method. A value returned through this
    shared helper is, to CodeQL's data-flow analysis, the result of every method that
    calls it, so ``list_secrets`` would taint ``get_topology`` and raise false
    py/clear-text-logging-sensitive-data alerts wherever a result is printed. The same
    applies to ``call_with_retry_async``.

    ``initiating`` names an initiating operation: a 429 / 503 then raises
    :class:`BackpressureError` at once, or once the budget is spent when
    ``retry_backpressure`` (the opt-in) is set.

    ``retry_unknown_outcome`` (the opt-in) also retries failures whose outcome is
    unknown (see :func:`is_unknown_outcome`); ``on_retry`` is called only for
    not-applied failures. Once an attempt had an unknown outcome, a later terminal
    failure (fail-fast backpressure, a spent budget, a client error or a local
    admission rejection) raises that unknown outcome instead, so the caller never sees a "safe to resend" error for a call that
    may already have been applied.
    """
    attempt = 0
    unknown: BaseException | None = None
    while True:
        attempt += 1
        try:
            return invoke()
        except Exception as exc:
            not_applied = is_not_applied(exc)
            bp = initiating is not None and _is_backpressure_answer(exc)
            if bp and not retry_backpressure:
                _raise_preserving_unknown(unknown, exc)
                raise _as_backpressure_error(exc, initiating, attempt) from exc
            if not not_applied and not (
                retry_unknown_outcome and is_unknown_outcome(exc)
            ):
                _raise_preserving_unknown(unknown, exc)
                raise
            if not not_applied:
                unknown = exc
            delay = _next_delay_s(attempt, max_attempts, random)
            if delay is None or _past_deadline(clock, delay, deadline):
                if not_applied:
                    _raise_preserving_unknown(unknown, exc)
                if bp:
                    raise _as_backpressure_error(exc, initiating, attempt) from exc
                raise
            if on_retry is not None and not_applied:
                on_retry(exc)
            clock.sleep_sync(delay)


async def _call_with_retry_async(
    invoke: Callable[[], Awaitable[T]],
    max_attempts: int,
    clock: Clock,
    random: RandomSource,
    on_retry: Callable[[BaseException], Awaitable[None]] | None = None,
    deadline: float | None = None,
    initiating: str | None = None,
    retry_backpressure: bool = False,
    retry_unknown_outcome: bool = False,
) -> T:
    attempt = 0
    unknown: BaseException | None = None
    while True:
        attempt += 1
        try:
            return await invoke()
        except Exception as exc:
            not_applied = is_not_applied(exc)
            bp = initiating is not None and _is_backpressure_answer(exc)
            if bp and not retry_backpressure:
                _raise_preserving_unknown(unknown, exc)
                raise _as_backpressure_error(exc, initiating, attempt) from exc
            if not not_applied and not (
                retry_unknown_outcome and is_unknown_outcome(exc)
            ):
                _raise_preserving_unknown(unknown, exc)
                raise
            if not not_applied:
                unknown = exc
            delay = _next_delay_s(attempt, max_attempts, random)
            if delay is None or _past_deadline(clock, delay, deadline):
                if not_applied:
                    _raise_preserving_unknown(unknown, exc)
                if bp:
                    raise _as_backpressure_error(exc, initiating, attempt) from exc
                raise
            if on_retry is not None and not_applied:
                await on_retry(exc)
            await clock.sleep(delay)


def call_with_retry_sync(
    invoke: Callable[[], T],
    max_attempts: int,
    clock: Clock,
    random: RandomSource,
    on_retry: Callable[[BaseException], None] | None = None,
    deadline: float | None = None,
    initiating: str | None = None,
    retry_backpressure: bool = False,
    retry_unknown_outcome: bool = False,
    initiation_limiter: SyncInitiationLimiter | None = None,
) -> T:
    """See :func:`_call_with_retry_sync`. An initiating call first takes a slot from
    ``initiation_limiter`` (raising :class:`InitiationLimitError` when it is full) and
    holds it for the whole call, retries included."""
    held = (
        initiation_limiter.acquire(initiating)
        if initiation_limiter is not None and initiating is not None
        else False
    )
    try:
        return _call_with_retry_sync(
            invoke,
            max_attempts,
            clock,
            random,
            on_retry,
            deadline,
            initiating,
            retry_backpressure,
            retry_unknown_outcome,
        )
    finally:
        if held and initiation_limiter is not None:
            initiation_limiter.release()


async def call_with_retry_async(
    invoke: Callable[[], Awaitable[T]],
    max_attempts: int,
    clock: Clock,
    random: RandomSource,
    on_retry: Callable[[BaseException], Awaitable[None]] | None = None,
    deadline: float | None = None,
    initiating: str | None = None,
    retry_backpressure: bool = False,
    retry_unknown_outcome: bool = False,
    initiation_limiter: AsyncInitiationLimiter | None = None,
) -> T:
    """Async twin of :func:`call_with_retry_sync`."""
    held = (
        await initiation_limiter.acquire(initiating)
        if initiation_limiter is not None and initiating is not None
        else False
    )
    try:
        return await _call_with_retry_async(
            invoke,
            max_attempts,
            clock,
            random,
            on_retry,
            deadline,
            initiating,
            retry_backpressure,
            retry_unknown_outcome,
        )
    finally:
        if held and initiation_limiter is not None:
            await initiation_limiter.release()
