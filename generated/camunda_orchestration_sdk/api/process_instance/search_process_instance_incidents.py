from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.incident_search_query import IncidentSearchQuery
from ...models.incident_search_query_result import IncidentSearchQueryResult
from ...models.problem_detail import ProblemDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    process_instance_key: str, *, body: IncidentSearchQuery | Unset = UNSET
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/process-instances/{process_instance_key}/incidents/search".format(
            process_instance_key=quote(str(process_instance_key), safe="")
        ),
    }
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()
    headers["Content-Type"] = "application/json"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> IncidentSearchQueryResult | ProblemDetail | None:
    if response.status_code == 200:
        response_200 = IncidentSearchQueryResult.from_dict(response.json())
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
) -> Response[IncidentSearchQueryResult | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: IncidentSearchQuery | Unset = UNSET,
) -> Response[IncidentSearchQueryResult | ProblemDetail]:
    """Search related incidents

     Search for incidents caused by the process instance or any of its called process or decision
    instances.

    Although the `processInstanceKey` is provided as a path parameter to indicate the root process
    instance,
    you may also include a `processInstanceKey` within the filter object to narrow results to specific
    child process instances. This is useful, for example, if you want to isolate incidents associated
    with
    subprocesses or called processes under the root instance while excluding incidents directly tied to
    the root.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (IncidentSearchQuery | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IncidentSearchQueryResult | ProblemDetail]
    """
    kwargs = _get_kwargs(process_instance_key=process_instance_key, body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: IncidentSearchQuery | Unset = UNSET,
    **kwargs: Any,
) -> IncidentSearchQueryResult:
    """Search related incidents

     Search for incidents caused by the process instance or any of its called process or decision
    instances.

    Although the `processInstanceKey` is provided as a path parameter to indicate the root process
    instance,
    you may also include a `processInstanceKey` within the filter object to narrow results to specific
    child process instances. This is useful, for example, if you want to isolate incidents associated
    with
    subprocesses or called processes under the root instance while excluding incidents directly tied to
    the root.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (IncidentSearchQuery | Unset):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. The process instance with the given key was not found.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        IncidentSearchQueryResult"""
    try:
        response = sync_detailed(
            process_instance_key=process_instance_key, client=client, body=body
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "search_process_instance_incidents"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="search_process_instance_incidents",
        )
    assert response.parsed is not None
    return cast(IncidentSearchQueryResult, response.parsed)


async def asyncio_detailed(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: IncidentSearchQuery | Unset = UNSET,
) -> Response[IncidentSearchQueryResult | ProblemDetail]:
    """Search related incidents

     Search for incidents caused by the process instance or any of its called process or decision
    instances.

    Although the `processInstanceKey` is provided as a path parameter to indicate the root process
    instance,
    you may also include a `processInstanceKey` within the filter object to narrow results to specific
    child process instances. This is useful, for example, if you want to isolate incidents associated
    with
    subprocesses or called processes under the root instance while excluding incidents directly tied to
    the root.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (IncidentSearchQuery | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[IncidentSearchQueryResult | ProblemDetail]
    """
    kwargs = _get_kwargs(process_instance_key=process_instance_key, body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: IncidentSearchQuery | Unset = UNSET,
    **kwargs: Any,
) -> IncidentSearchQueryResult:
    """Search related incidents

     Search for incidents caused by the process instance or any of its called process or decision
    instances.

    Although the `processInstanceKey` is provided as a path parameter to indicate the root process
    instance,
    you may also include a `processInstanceKey` within the filter object to narrow results to specific
    child process instances. This is useful, for example, if you want to isolate incidents associated
    with
    subprocesses or called processes under the root instance while excluding incidents directly tied to
    the root.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (IncidentSearchQuery | Unset):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnauthorizedError: If the response status code is 401. The request lacks valid authentication credentials.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. The process instance with the given key was not found.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        IncidentSearchQueryResult"""
    try:
        response = await asyncio_detailed(
            process_instance_key=process_instance_key, client=client, body=body
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "search_process_instance_incidents"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 401:
            raise errors.UnauthorizedError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="search_process_instance_incidents",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="search_process_instance_incidents",
        )
    assert response.parsed is not None
    return cast(IncidentSearchQueryResult, response.parsed)
