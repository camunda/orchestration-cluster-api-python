from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem_detail import ProblemDetail
from ...models.variable_history_item_result import VariableHistoryItemResult
from ...types import Response


def _get_kwargs(variable_history_item_key: str) -> dict[str, Any]:
    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/variables/history/{variable_history_item_key}".format(
            variable_history_item_key=quote(str(variable_history_item_key), safe="")
        ),
    }
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ProblemDetail | VariableHistoryItemResult | None:
    if response.status_code == 200:
        response_200 = VariableHistoryItemResult.from_dict(response.json())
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
    if response.status_code == 404:
        try:
            response_404 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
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
) -> Response[ProblemDetail | VariableHistoryItemResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    variable_history_item_key: str, *, client: AuthenticatedClient
) -> Response[ProblemDetail | VariableHistoryItemResult]:
    """Get variable history item

     Get a variable history item by its key.

    A variable history item records one change of a variable. Unlike the variable history
    search, this endpoint returns the full value of the variable after the change and doesn't
    truncate it.

    Args:
        variable_history_item_key (str): System-generated key for a variable history item.
            Example: 2251799813683999.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ProblemDetail | VariableHistoryItemResult]
    """
    kwargs = _get_kwargs(variable_history_item_key=variable_history_item_key)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    variable_history_item_key: str, *, client: AuthenticatedClient, **kwargs: Any
) -> VariableHistoryItemResult:
    """Get variable history item

     Get a variable history item by its key.

    A variable history item records one change of a variable. Unlike the variable history
    search, this endpoint returns the full value of the variable after the change and doesn't
    truncate it.

    Args:
        variable_history_item_key (str): System-generated key for a variable history item.
            Example: 2251799813683999.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. The variable history item with the given key was not found.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        VariableHistoryItemResult"""
    response = sync_detailed(
        variable_history_item_key=variable_history_item_key, client=client
    )
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="get_variable_history_item",
        )
    assert response.parsed is not None
    return cast(VariableHistoryItemResult, response.parsed)


async def asyncio_detailed(
    variable_history_item_key: str, *, client: AuthenticatedClient
) -> Response[ProblemDetail | VariableHistoryItemResult]:
    """Get variable history item

     Get a variable history item by its key.

    A variable history item records one change of a variable. Unlike the variable history
    search, this endpoint returns the full value of the variable after the change and doesn't
    truncate it.

    Args:
        variable_history_item_key (str): System-generated key for a variable history item.
            Example: 2251799813683999.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ProblemDetail | VariableHistoryItemResult]
    """
    kwargs = _get_kwargs(variable_history_item_key=variable_history_item_key)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    variable_history_item_key: str, *, client: AuthenticatedClient, **kwargs: Any
) -> VariableHistoryItemResult:
    """Get variable history item

     Get a variable history item by its key.

    A variable history item records one change of a variable. Unlike the variable history
    search, this endpoint returns the full value of the variable after the change and doesn't
    truncate it.

    Args:
        variable_history_item_key (str): System-generated key for a variable history item.
            Example: 2251799813683999.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. The variable history item with the given key was not found.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        VariableHistoryItemResult"""
    response = await asyncio_detailed(
        variable_history_item_key=variable_history_item_key, client=client
    )
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="get_variable_history_item",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="get_variable_history_item",
        )
    assert response.parsed is not None
    return cast(VariableHistoryItemResult, response.parsed)
