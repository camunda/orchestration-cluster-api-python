from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem_detail import ProblemDetail
from ...types import Response


def _get_kwargs(group_id: str, client_id: str) -> dict[str, Any]:
    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/groups/{group_id}/clients/{client_id}".format(
            group_id=quote(str(group_id), safe=""),
            client_id=quote(str(client_id), safe=""),
        ),
    }
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ProblemDetail | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204
    if response.status_code == 400:
        try:
            response_400 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_400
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
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    group_id: str, client_id: str, *, client: AuthenticatedClient
) -> Response[Any | ProblemDetail]:
    """Assign a client to a group

     Assigns a client to a group, making it a member of the group.
    Members of the group inherit the group authorizations, roles, and tenant assignments.

    Args:
        group_id (str): The unique identifier of a group. Example: engineering.
        client_id (str): The unique identifier of an OAuth client.
            Minted outside the Camunda REST API: in SaaS by Console, in Self-Managed
            with OIDC by the external identity provider (e.g. EntraID, Keycloak,
            Okta). In Self-Managed with Basic authentication, machine-to-machine
            applications are modelled as users instead — see the user identifier.
             Example: my-application.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ProblemDetail]
    """
    kwargs = _get_kwargs(group_id=group_id, client_id=client_id)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    group_id: str, client_id: str, *, client: AuthenticatedClient, **kwargs: Any
) -> None:
    """Assign a client to a group

     Assigns a client to a group, making it a member of the group.
    Members of the group inherit the group authorizations, roles, and tenant assignments.

    Args:
        group_id (str): The unique identifier of a group. Example: engineering.
        client_id (str): The unique identifier of an OAuth client.
            Minted outside the Camunda REST API: in SaaS by Console, in Self-Managed
            with OIDC by the external identity provider (e.g. EntraID, Keycloak,
            Okta). In Self-Managed with Basic authentication, machine-to-machine
            applications are modelled as users instead — see the user identifier.
             Example: my-application.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. The group with the given ID was not found.
        errors.ConflictError: If the response status code is 409. The client with the given ID is already assigned to the group.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        None"""
    try:
        response = sync_detailed(group_id=group_id, client_id=client_id, client=client)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "assign_client_to_group"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 409:
            raise errors.ConflictError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="assign_client_to_group",
        )
    return None


async def asyncio_detailed(
    group_id: str, client_id: str, *, client: AuthenticatedClient
) -> Response[Any | ProblemDetail]:
    """Assign a client to a group

     Assigns a client to a group, making it a member of the group.
    Members of the group inherit the group authorizations, roles, and tenant assignments.

    Args:
        group_id (str): The unique identifier of a group. Example: engineering.
        client_id (str): The unique identifier of an OAuth client.
            Minted outside the Camunda REST API: in SaaS by Console, in Self-Managed
            with OIDC by the external identity provider (e.g. EntraID, Keycloak,
            Okta). In Self-Managed with Basic authentication, machine-to-machine
            applications are modelled as users instead — see the user identifier.
             Example: my-application.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ProblemDetail]
    """
    kwargs = _get_kwargs(group_id=group_id, client_id=client_id)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    group_id: str, client_id: str, *, client: AuthenticatedClient, **kwargs: Any
) -> None:
    """Assign a client to a group

     Assigns a client to a group, making it a member of the group.
    Members of the group inherit the group authorizations, roles, and tenant assignments.

    Args:
        group_id (str): The unique identifier of a group. Example: engineering.
        client_id (str): The unique identifier of an OAuth client.
            Minted outside the Camunda REST API: in SaaS by Console, in Self-Managed
            with OIDC by the external identity provider (e.g. EntraID, Keycloak,
            Okta). In Self-Managed with Basic authentication, machine-to-machine
            applications are modelled as users instead — see the user identifier.
             Example: my-application.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.ForbiddenError: If the response status code is 403. Forbidden. The request is not allowed.
        errors.NotFoundError: If the response status code is 404. The group with the given ID was not found.
        errors.ConflictError: If the response status code is 409. The client with the given ID is already assigned to the group.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        None"""
    try:
        response = await asyncio_detailed(
            group_id=group_id, client_id=client_id, client=client
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "assign_client_to_group"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 409:
            raise errors.ConflictError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="assign_client_to_group",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="assign_client_to_group",
        )
    return None
