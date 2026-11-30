from http import HTTPStatus
from typing import Any, cast
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem_detail import ProblemDetail
from ...models.restore_status_response import RestoreStatusResponse
from ...types import Response


def _get_kwargs() -> dict[str, Any]:
    _kwargs: dict[str, Any] = {"method": "get", "url": "/restore"}
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ProblemDetail | RestoreStatusResponse | None:
    if response.status_code == 200:
        response_200 = RestoreStatusResponse.from_dict(response.json())
        return response_200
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
    if response.status_code == 404:
        response_404 = cast(Any, None)
        return response_404
    if response.status_code == 500:
        try:
            response_500 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_500
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ProblemDetail | RestoreStatusResponse]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *, client: AuthenticatedClient
) -> Response[Any | ProblemDetail | RestoreStatusResponse]:
    """Get the status of the restore that is currently in progress

     Returns the status of the restore that is currently in progress, reported per broker and per
    partition. There is at most one restore in flight at any time. Once the restore has finished this
    endpoint returns 404; the per-partition detail is not retained after completion.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ProblemDetail | RestoreStatusResponse]
    """
    kwargs = _get_kwargs()
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(*, client: AuthenticatedClient, **kwargs: Any) -> RestoreStatusResponse:
    """Get the status of the restore that is currently in progress

     Returns the status of the restore that is currently in progress, reported per broker and per
    partition. There is at most one restore in flight at any time. Once the restore has finished this
    endpoint returns 404; the per-partition detail is not retained after completion.

    Raises:
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. No restore is currently in progress.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        RestoreStatusResponse"""
    try:
        response = sync_detailed(client=client)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "get_restore_status"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_restore_status",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_restore_status",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=response.parsed,
                operation_id="get_restore_status",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_restore_status",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="get_restore_status"
        )
    assert response.parsed is not None
    return cast(RestoreStatusResponse, response.parsed)


async def asyncio_detailed(
    *, client: AuthenticatedClient
) -> Response[Any | ProblemDetail | RestoreStatusResponse]:
    """Get the status of the restore that is currently in progress

     Returns the status of the restore that is currently in progress, reported per broker and per
    partition. There is at most one restore in flight at any time. Once the restore has finished this
    endpoint returns 404; the per-partition detail is not retained after completion.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ProblemDetail | RestoreStatusResponse]
    """
    kwargs = _get_kwargs()
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    *, client: AuthenticatedClient, **kwargs: Any
) -> RestoreStatusResponse:
    """Get the status of the restore that is currently in progress

     Returns the status of the restore that is currently in progress, reported per broker and per
    partition. There is at most one restore in flight at any time. Once the restore has finished this
    endpoint returns 404; the per-partition detail is not retained after completion.

    Raises:
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. No restore is currently in progress.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        RestoreStatusResponse"""
    try:
        response = await asyncio_detailed(client=client)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "get_restore_status"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_restore_status",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_restore_status",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=response.parsed,
                operation_id="get_restore_status",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_restore_status",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="get_restore_status"
        )
    assert response.parsed is not None
    return cast(RestoreStatusResponse, response.parsed)
