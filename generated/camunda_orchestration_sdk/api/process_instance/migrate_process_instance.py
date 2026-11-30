from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.problem_detail import ProblemDetail
from ...models.process_instance_migration_instruction import (
    ProcessInstanceMigrationInstruction,
)
from ...types import Response


def _get_kwargs(
    process_instance_key: str, *, body: ProcessInstanceMigrationInstruction
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/process-instances/{process_instance_key}/migration".format(
            process_instance_key=quote(str(process_instance_key), safe="")
        ),
    }
    _kwargs["json"] = body.to_dict()
    headers["Content-Type"] = "application/json"
    _kwargs["headers"] = headers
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
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: ProcessInstanceMigrationInstruction,
) -> Response[Any | ProblemDetail]:
    """Migrate process instance

     Migrates a process instance to a new process definition.
    This request can contain multiple mapping instructions to define mapping between the active
    process instance's elements and target process definition elements.

    Use this to upgrade a process instance to a new version of a process or to
    a different process definition, e.g. to keep your running instances up-to-date with the
    latest process improvements.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (ProcessInstanceMigrationInstruction): The migration instructions describe how to
            migrate a process instance from one process definition to another.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ProblemDetail]
    """
    kwargs = _get_kwargs(process_instance_key=process_instance_key, body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: ProcessInstanceMigrationInstruction,
    **kwargs: Any,
) -> None:
    """Migrate process instance

     Migrates a process instance to a new process definition.
    This request can contain multiple mapping instructions to define mapping between the active
    process instance's elements and target process definition elements.

    Use this to upgrade a process instance to a new version of a process or to
    a different process definition, e.g. to keep your running instances up-to-date with the
    latest process improvements.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (ProcessInstanceMigrationInstruction): The migration instructions describe how to
            migrate a process instance from one process definition to another.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.NotFoundError: If the response status code is 404. The process instance is not found.
        errors.ConflictError: If the response status code is 409. The process instance migration failed. More details are provided in the response body.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        None"""
    try:
        response = sync_detailed(
            process_instance_key=process_instance_key, client=client, body=body
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "migrate_process_instance"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 409:
            raise errors.ConflictError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="migrate_process_instance",
        )
    return None


async def asyncio_detailed(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: ProcessInstanceMigrationInstruction,
) -> Response[Any | ProblemDetail]:
    """Migrate process instance

     Migrates a process instance to a new process definition.
    This request can contain multiple mapping instructions to define mapping between the active
    process instance's elements and target process definition elements.

    Use this to upgrade a process instance to a new version of a process or to
    a different process definition, e.g. to keep your running instances up-to-date with the
    latest process improvements.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (ProcessInstanceMigrationInstruction): The migration instructions describe how to
            migrate a process instance from one process definition to another.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ProblemDetail]
    """
    kwargs = _get_kwargs(process_instance_key=process_instance_key, body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    process_instance_key: str,
    *,
    client: AuthenticatedClient,
    body: ProcessInstanceMigrationInstruction,
    **kwargs: Any,
) -> None:
    """Migrate process instance

     Migrates a process instance to a new process definition.
    This request can contain multiple mapping instructions to define mapping between the active
    process instance's elements and target process definition elements.

    Use this to upgrade a process instance to a new version of a process or to
    a different process definition, e.g. to keep your running instances up-to-date with the
    latest process improvements.

    Args:
        process_instance_key (str): System-generated key for a process instance. Example:
            2251799813690746.
        body (ProcessInstanceMigrationInstruction): The migration instructions describe how to
            migrate a process instance from one process definition to another.

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.NotFoundError: If the response status code is 404. The process instance is not found.
        errors.ConflictError: If the response status code is 409. The process instance migration failed. More details are provided in the response body.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        None"""
    try:
        response = await asyncio_detailed(
            process_instance_key=process_instance_key, client=client, body=body
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "migrate_process_instance"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 409:
            raise errors.ConflictError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="migrate_process_instance",
            )
        raise errors.UnexpectedStatus(
            response.status_code,
            response.content,
            operation_id="migrate_process_instance",
        )
    return None
