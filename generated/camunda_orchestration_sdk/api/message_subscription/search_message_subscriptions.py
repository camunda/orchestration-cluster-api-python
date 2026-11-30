from http import HTTPStatus
from typing import Any, cast
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.message_subscription_search_query import MessageSubscriptionSearchQuery
from ...models.message_subscription_search_query_result import (
    MessageSubscriptionSearchQueryResult,
)
from ...models.problem_detail import ProblemDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *, body: MessageSubscriptionSearchQuery | Unset = UNSET
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {"method": "post", "url": "/message-subscriptions/search"}
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()
    headers["Content-Type"] = "application/json"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> MessageSubscriptionSearchQueryResult | ProblemDetail | None:
    if response.status_code == 200:
        response_200 = MessageSubscriptionSearchQueryResult.from_dict(response.json())
        return response_200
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
) -> Response[MessageSubscriptionSearchQueryResult | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *, client: AuthenticatedClient, body: MessageSubscriptionSearchQuery | Unset = UNSET
) -> Response[MessageSubscriptionSearchQueryResult | ProblemDetail]:
    """Search message subscriptions

     Search for message subscriptions based on given criteria.

    By default, both start and intermediate event subscriptions are returned. Use the
    `messageSubscriptionType` filter to restrict results to a single type.

    **Version notes:**
    - Start event subscriptions are only captured for deployments made with 8.10 or later.
    - The `messageSubscriptionType` field is only populated for data created
      with Camunda 8.10 or later. For pre-8.10 data, intermediate event entries have no
      `messageSubscriptionType` value stored. For convenience, the API returns `PROCESS_EVENT`
      as a default for such search results, though.
    - Searching for intermediate event subscriptions **including legacy data** can be achieved
      by filtering for `messageSubscriptionType` not matching `START_EVENT`.

    Args:
        body (MessageSubscriptionSearchQuery | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MessageSubscriptionSearchQueryResult | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: MessageSubscriptionSearchQuery | Unset = UNSET,
    **kwargs: Any,
) -> MessageSubscriptionSearchQueryResult:
    """Search message subscriptions

     Search for message subscriptions based on given criteria.

    By default, both start and intermediate event subscriptions are returned. Use the
    `messageSubscriptionType` filter to restrict results to a single type.

    **Version notes:**
    - Start event subscriptions are only captured for deployments made with 8.10 or later.
    - The `messageSubscriptionType` field is only populated for data created
      with Camunda 8.10 or later. For pre-8.10 data, intermediate event entries have no
      `messageSubscriptionType` value stored. For convenience, the API returns `PROCESS_EVENT`
      as a default for such search results, though.
    - Searching for intermediate event subscriptions **including legacy data** can be achieved
      by filtering for `messageSubscriptionType` not matching `START_EVENT`.

    Args:
        body (MessageSubscriptionSearchQuery | Unset):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        MessageSubscriptionSearchQueryResult"""
    try:
        response = sync_detailed(client=client, body=body)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "search_message_subscriptions"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="search_message_subscriptions",
        )
    assert response.parsed is not None
    return cast(MessageSubscriptionSearchQueryResult, response.parsed)


async def asyncio_detailed(
    *, client: AuthenticatedClient, body: MessageSubscriptionSearchQuery | Unset = UNSET
) -> Response[MessageSubscriptionSearchQueryResult | ProblemDetail]:
    """Search message subscriptions

     Search for message subscriptions based on given criteria.

    By default, both start and intermediate event subscriptions are returned. Use the
    `messageSubscriptionType` filter to restrict results to a single type.

    **Version notes:**
    - Start event subscriptions are only captured for deployments made with 8.10 or later.
    - The `messageSubscriptionType` field is only populated for data created
      with Camunda 8.10 or later. For pre-8.10 data, intermediate event entries have no
      `messageSubscriptionType` value stored. For convenience, the API returns `PROCESS_EVENT`
      as a default for such search results, though.
    - Searching for intermediate event subscriptions **including legacy data** can be achieved
      by filtering for `messageSubscriptionType` not matching `START_EVENT`.

    Args:
        body (MessageSubscriptionSearchQuery | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MessageSubscriptionSearchQueryResult | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: MessageSubscriptionSearchQuery | Unset = UNSET,
    **kwargs: Any,
) -> MessageSubscriptionSearchQueryResult:
    """Search message subscriptions

     Search for message subscriptions based on given criteria.

    By default, both start and intermediate event subscriptions are returned. Use the
    `messageSubscriptionType` filter to restrict results to a single type.

    **Version notes:**
    - Start event subscriptions are only captured for deployments made with 8.10 or later.
    - The `messageSubscriptionType` field is only populated for data created
      with Camunda 8.10 or later. For pre-8.10 data, intermediate event entries have no
      `messageSubscriptionType` value stored. For convenience, the API returns `PROCESS_EVENT`
      as a default for such search results, though.
    - Searching for intermediate event subscriptions **including legacy data** can be achieved
      by filtering for `messageSubscriptionType` not matching `START_EVENT`.

    Args:
        body (MessageSubscriptionSearchQuery | Unset):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        MessageSubscriptionSearchQueryResult"""
    try:
        response = await asyncio_detailed(client=client, body=body)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "search_message_subscriptions"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_message_subscriptions",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="search_message_subscriptions",
        )
    assert response.parsed is not None
    return cast(MessageSubscriptionSearchQueryResult, response.parsed)
