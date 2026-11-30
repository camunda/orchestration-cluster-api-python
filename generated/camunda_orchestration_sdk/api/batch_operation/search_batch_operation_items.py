from http import HTTPStatus
from typing import Any, cast
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.batch_operation_item_search_query import BatchOperationItemSearchQuery
from ...models.batch_operation_item_search_query_result import (
    BatchOperationItemSearchQueryResult,
)
from ...models.problem_detail import ProblemDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *, body: BatchOperationItemSearchQuery | Unset = UNSET
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {"method": "post", "url": "/batch-operation-items/search"}
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()
    headers["Content-Type"] = "application/json"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BatchOperationItemSearchQueryResult | ProblemDetail | None:
    if response.status_code == 200:
        response_200 = BatchOperationItemSearchQueryResult.from_dict(response.json())
        return response_200
    if response.status_code == 400:
        try:
            response_400 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_400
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
) -> Response[BatchOperationItemSearchQueryResult | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *, client: AuthenticatedClient, body: BatchOperationItemSearchQuery | Unset = UNSET
) -> Response[BatchOperationItemSearchQueryResult | ProblemDetail]:
    """Search batch operation items

     Search for batch operation items based on given criteria.

    Args:
        body (BatchOperationItemSearchQuery | Unset): Batch operation item search request.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BatchOperationItemSearchQueryResult | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: BatchOperationItemSearchQuery | Unset = UNSET,
    **kwargs: Any,
) -> BatchOperationItemSearchQueryResult:
    """Search batch operation items

     Search for batch operation items based on given criteria.

    Args:
        body (BatchOperationItemSearchQuery | Unset): Batch operation item search request.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        BatchOperationItemSearchQueryResult"""
    try:
        response = sync_detailed(client=client, body=body)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "search_batch_operation_items"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_batch_operation_items",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_batch_operation_items",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="search_batch_operation_items",
        )
    assert response.parsed is not None
    return cast(BatchOperationItemSearchQueryResult, response.parsed)


async def asyncio_detailed(
    *, client: AuthenticatedClient, body: BatchOperationItemSearchQuery | Unset = UNSET
) -> Response[BatchOperationItemSearchQueryResult | ProblemDetail]:
    """Search batch operation items

     Search for batch operation items based on given criteria.

    Args:
        body (BatchOperationItemSearchQuery | Unset): Batch operation item search request.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BatchOperationItemSearchQueryResult | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: BatchOperationItemSearchQuery | Unset = UNSET,
    **kwargs: Any,
) -> BatchOperationItemSearchQueryResult:
    """Search batch operation items

     Search for batch operation items based on given criteria.

    Args:
        body (BatchOperationItemSearchQuery | Unset): Batch operation item search request.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        BatchOperationItemSearchQueryResult"""
    try:
        response = await asyncio_detailed(client=client, body=body)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "search_batch_operation_items"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_batch_operation_items",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_batch_operation_items",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="search_batch_operation_items",
        )
    assert response.parsed is not None
    return cast(BatchOperationItemSearchQueryResult, response.parsed)
