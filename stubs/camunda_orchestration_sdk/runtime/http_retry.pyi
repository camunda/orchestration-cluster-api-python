from __future__ import annotations

from typing import Awaitable, Callable, TypeVar
import httpx
from .clock import Clock
from .initiation_limiter import AsyncInitiationLimiter, SyncInitiationLimiter
from .random_source import RandomSource

T = TypeVar("T")
DEFAULT_HTTP_RETRY_MAX_ATTEMPTS = 3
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

class BackpressureError(Exception):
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
    ) -> None: ...

def _is_backpressure_answer(exc: BaseException) -> bool: ...
def _as_backpressure_error(
    exc: BaseException, operation_id: str | None, attempts: int
) -> BackpressureError: ...
def resolve_max_attempts(configured: object) -> int: ...
def is_not_applied(exc: BaseException) -> bool: ...
def is_unknown_outcome(exc: BaseException) -> bool: ...
def _next_delay_s(
    attempt: int, max_attempts: int, random: RandomSource
) -> float | None: ...
def _past_deadline(clock: Clock, delay: float, deadline: float | None) -> bool: ...
def _raise_preserving_unknown(
    unknown: BaseException | None, final: BaseException
) -> None: ...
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
) -> T: ...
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
) -> T: ...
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
) -> T: ...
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
) -> T: ...
