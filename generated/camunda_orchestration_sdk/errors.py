"""Per-status error classes raised by SDK API methods."""

from __future__ import annotations

from typing import Any


class ApiError(Exception):
    """Base class for API errors raised by SDK methods.

    Attributes:
        status_code: The HTTP status code returned by the server.
        content: The raw response body as bytes.
        parsed: The parsed error model (typically ProblemDetail), or None.
        operation_id: The SDK operation that raised this error (e.g. 'create_process_instance').
        job_key: The job the operation targeted, for operations that take a job key; else None.
    """

    status_code: int
    content: bytes
    parsed: Any | None
    operation_id: str | None
    job_key: str | None

    def __init__(
        self,
        *,
        status_code: int,
        content: bytes,
        parsed: Any | None = None,
        operation_id: str | None = None,
        job_key: str | None = None,
    ):
        self.status_code = status_code
        self.content = content
        self.parsed = parsed
        self.operation_id = operation_id
        self.job_key = job_key

        super().__init__(self._build_message())

    def _build_message(self) -> str:
        parsed_name = type(self.parsed).__name__ if self.parsed is not None else "None"
        op = f" [{self.operation_id}]" if self.operation_id else ""
        try:
            content_text = self.content.decode(errors="ignore")
        except Exception:
            content_text = "<binary>"
        return f"HTTP {self.status_code}{op} ({parsed_name})\n\nResponse content:\n{content_text}"


class UnexpectedStatus(ApiError):
    """Raised when the server returns a status code that is not handled/parsed by the SDK."""

    def __init__(
        self,
        status_code: int,
        content: bytes,
        *,
        operation_id: str | None = None,
        job_key: str | None = None,
    ):
        super().__init__(
            status_code=status_code,
            content=content,
            parsed=None,
            operation_id=operation_id,
            job_key=job_key,
        )


class MissingRequiredFieldError(KeyError):
    """A response omitted a field the API contract requires.

    Since Camunda 8.9 the server sends every response field, using ``null`` for no value, so a
    missing field is a contract violation, most often an SDK/server version mismatch.

    Attributes:
        model: The model being decoded (e.g. ``ActivatedJobResult``).
        field: The wire name of the missing field (e.g. ``jobLeaseToken``).
    """

    model: str
    field: str

    def __init__(self, model: str, field: str) -> None:
        super().__init__(field)
        self.model = model
        self.field = field

    def __str__(self) -> str:
        return (
            f"{self.model} response is missing required field {self.field!r}. The server "
            "sends every field the API contract requires, so this usually means the server "
            "and SDK versions do not match."
        )


class BadRequestError(ApiError):
    """Raised when the server returns HTTP 400. The provided data is not valid."""


class UnauthorizedError(ApiError):
    """Raised when the server returns HTTP 401. Authentication credentials are missing or invalid."""


class PaymentRequiredError(ApiError):
    """Raised when the server returns HTTP 402. Payment is required."""


class ForbiddenError(ApiError):
    """Raised when the server returns HTTP 403. The request is not allowed."""


class NotFoundError(ApiError):
    """Raised when the server returns HTTP 404. The requested resource was not found."""


class MethodNotAllowedError(ApiError):
    """Raised when the server returns HTTP 405. The HTTP method is not allowed for this resource."""


class NotAcceptableError(ApiError):
    """Raised when the server returns HTTP 406. The requested content type is not acceptable."""


class RequestTimeoutError(ApiError):
    """Raised when the server returns HTTP 408. The request timed out."""


class ConflictError(ApiError):
    """Raised when the server returns HTTP 409. The request conflicts with the current state of the resource."""


class GoneError(ApiError):
    """Raised when the server returns HTTP 410. The requested resource is no longer available."""


class PreconditionFailedError(ApiError):
    """Raised when the server returns HTTP 412. A precondition for the request was not met."""


class PayloadTooLargeError(ApiError):
    """Raised when the server returns HTTP 413. The payload is too large."""


class UnsupportedMediaTypeError(ApiError):
    """Raised when the server returns HTTP 415. The media type is not supported."""


class UnprocessableEntityError(ApiError):
    """Raised when the server returns HTTP 422. The request is syntactically correct but semantically invalid."""


class TooManyRequestsError(ApiError):
    """Raised when the server returns HTTP 429. Too many requests. Rate limit exceeded."""


class InternalServerErrorError(ApiError):
    """Raised when the server returns HTTP 500. An unexpected error occurred on the server."""


class NotImplementedError_(ApiError):
    """Raised when the server returns HTTP 501. The server does not support this operation."""


class BadGatewayError(ApiError):
    """Raised when the server returns HTTP 502. The upstream server returned an invalid response."""


class ServiceUnavailableError(ApiError):
    """Raised when the server returns HTTP 503. The server is temporarily unavailable (backpressure or maintenance)."""


class GatewayTimeoutError(ApiError):
    """Raised when the server returns HTTP 504. The upstream server did not respond in time."""


__all__ = [
    "ApiError",
    "BadGatewayError",
    "BadRequestError",
    "ConflictError",
    "ForbiddenError",
    "GatewayTimeoutError",
    "GoneError",
    "InternalServerErrorError",
    "MethodNotAllowedError",
    "MissingRequiredFieldError",
    "NotAcceptableError",
    "NotFoundError",
    "NotImplementedError_",
    "PayloadTooLargeError",
    "PaymentRequiredError",
    "PreconditionFailedError",
    "RequestTimeoutError",
    "ServiceUnavailableError",
    "TooManyRequestsError",
    "UnauthorizedError",
    "UnexpectedStatus",
    "UnprocessableEntityError",
    "UnsupportedMediaTypeError",
]
