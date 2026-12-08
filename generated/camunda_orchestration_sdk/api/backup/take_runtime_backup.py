from http import HTTPStatus
from typing import Any, cast
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem_detail import ProblemDetail
from ...models.take_runtime_backup_request import TakeRuntimeBackupRequest
from ...models.take_runtime_backup_response import TakeRuntimeBackupResponse
from ...types import UNSET, Response, Unset


def _get_kwargs(*, body: TakeRuntimeBackupRequest | Unset = UNSET) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {"method": "post", "url": "/backups/runtime"}
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()
    headers["Content-Type"] = "application/json"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ProblemDetail | TakeRuntimeBackupResponse | None:
    if response.status_code == 202:
        response_202 = TakeRuntimeBackupResponse.from_dict(response.json())
        return response_202
    if response.status_code == 400:
        try:
            response_400 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_400
    if response.status_code == 401:
        try:
            response_401 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_401
    if response.status_code == 403:
        try:
            response_403 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_403
    if response.status_code == 409:
        try:
            response_409 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_409
    if response.status_code == 500:
        try:
            response_500 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_500
    if response.status_code == 503:
        try:
            response_503 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_503
    if response.status_code == 504:
        try:
            response_504 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_504
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ProblemDetail | TakeRuntimeBackupResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *, client: AuthenticatedClient, body: TakeRuntimeBackupRequest | Unset = UNSET
) -> Response[ProblemDetail | TakeRuntimeBackupResponse]:
    """Take a runtime backup

     Triggers a backup of runtime data on all partitions of the physical tenant.

    The `backupId` must be omitted if continuous backups and/or a backup or checkpoint
    schedule is enabled for the physical tenant, as the id is generated automatically.
    Otherwise, `backupId` is required. Physical tenants with an Elasticsearch or OpenSearch
    secondary storage always require a `backupId`, even with continuous backups enabled.

    Args:
        body (TakeRuntimeBackupRequest | Unset): Request body for taking a runtime backup.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ProblemDetail | TakeRuntimeBackupResponse]
    """
    kwargs = _get_kwargs(body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: TakeRuntimeBackupRequest | Unset = UNSET,
    **kwargs: Any,
) -> TakeRuntimeBackupResponse:
    """Take a runtime backup

     Triggers a backup of runtime data on all partitions of the physical tenant.

    The `backupId` must be omitted if continuous backups and/or a backup or checkpoint
    schedule is enabled for the physical tenant, as the id is generated automatically.
    Otherwise, `backupId` is required. Physical tenants with an Elasticsearch or OpenSearch
    secondary storage always require a `backupId`, even with continuous backups enabled.

    Args:
        body (TakeRuntimeBackupRequest | Unset): Request body for taking a runtime backup.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.ConflictError: If the response status code is 409. A backup with the same or a higher id already exists.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.GatewayTimeoutError: If the response status code is 504. The request from gateway to broker timed out.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        TakeRuntimeBackupResponse"""
    response = sync_detailed(client=client, body=body)
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 409:
            raise errors.ConflictError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 504:
            raise errors.GatewayTimeoutError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="take_runtime_backup"
        )
    assert response.parsed is not None
    return cast(TakeRuntimeBackupResponse, response.parsed)


async def asyncio_detailed(
    *, client: AuthenticatedClient, body: TakeRuntimeBackupRequest | Unset = UNSET
) -> Response[ProblemDetail | TakeRuntimeBackupResponse]:
    """Take a runtime backup

     Triggers a backup of runtime data on all partitions of the physical tenant.

    The `backupId` must be omitted if continuous backups and/or a backup or checkpoint
    schedule is enabled for the physical tenant, as the id is generated automatically.
    Otherwise, `backupId` is required. Physical tenants with an Elasticsearch or OpenSearch
    secondary storage always require a `backupId`, even with continuous backups enabled.

    Args:
        body (TakeRuntimeBackupRequest | Unset): Request body for taking a runtime backup.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ProblemDetail | TakeRuntimeBackupResponse]
    """
    kwargs = _get_kwargs(body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: TakeRuntimeBackupRequest | Unset = UNSET,
    **kwargs: Any,
) -> TakeRuntimeBackupResponse:
    """Take a runtime backup

     Triggers a backup of runtime data on all partitions of the physical tenant.

    The `backupId` must be omitted if continuous backups and/or a backup or checkpoint
    schedule is enabled for the physical tenant, as the id is generated automatically.
    Otherwise, `backupId` is required. Physical tenants with an Elasticsearch or OpenSearch
    secondary storage always require a `backupId`, even with continuous backups enabled.

    Args:
        body (TakeRuntimeBackupRequest | Unset): Request body for taking a runtime backup.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.ConflictError: If the response status code is 409. A backup with the same or a higher id already exists.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.GatewayTimeoutError: If the response status code is 504. The request from gateway to broker timed out.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        TakeRuntimeBackupResponse"""
    response = await asyncio_detailed(client=client, body=body)
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 409:
            raise errors.ConflictError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        if response.status_code == 504:
            raise errors.GatewayTimeoutError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="take_runtime_backup",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="take_runtime_backup"
        )
    assert response.parsed is not None
    return cast(TakeRuntimeBackupResponse, response.parsed)
