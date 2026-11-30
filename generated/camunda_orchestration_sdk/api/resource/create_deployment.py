from http import HTTPStatus
from typing import Any, cast
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_deployment_data import CreateDeploymentData
from ...models.deployment_result import DeploymentResult
from ...models.problem_detail import ProblemDetail
from ...types import Response


def _get_kwargs(*, body: CreateDeploymentData) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {"method": "post", "url": "/deployments"}
    _kwargs["files"] = body.to_multipart()
    headers["Content-Type"] = "multipart/form-data; boundary=+++"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeploymentResult | ProblemDetail | None:
    if response.status_code == 200:
        response_200 = DeploymentResult.from_dict(response.json())
        return response_200
    if response.status_code == 400:
        try:
            response_400 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_400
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
) -> Response[DeploymentResult | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *, client: AuthenticatedClient, body: CreateDeploymentData
) -> Response[DeploymentResult | ProblemDetail]:
    """Deploy resources

     Deploys one or more resources, including BPMN processes, DMN decision models, forms, RPA resources,
    and generic files.
    A deployment can contain any file type. Files that are not interpreted as BPMN, DMN, form, or RPA
    resources are stored as deployable generic resources in the engine.
    This is an atomic call, i.e. either all resources are deployed or none of them are.

    Args:
        body (CreateDeploymentData):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeploymentResult | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    *, client: AuthenticatedClient, body: CreateDeploymentData, **kwargs: Any
) -> DeploymentResult:
    """Deploy resources

     Deploys one or more resources, including BPMN processes, DMN decision models, forms, RPA resources,
    and generic files.
    A deployment can contain any file type. Files that are not interpreted as BPMN, DMN, form, or RPA
    resources are stored as deployable generic resources in the engine.
    This is an atomic call, i.e. either all resources are deployed or none of them are.

    Args:
        body (CreateDeploymentData):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        DeploymentResult"""
    try:
        response = sync_detailed(client=client, body=body)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "create_deployment"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_deployment",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_deployment",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="create_deployment"
        )
    assert response.parsed is not None
    return cast(DeploymentResult, response.parsed)


async def asyncio_detailed(
    *, client: AuthenticatedClient, body: CreateDeploymentData
) -> Response[DeploymentResult | ProblemDetail]:
    """Deploy resources

     Deploys one or more resources, including BPMN processes, DMN decision models, forms, RPA resources,
    and generic files.
    A deployment can contain any file type. Files that are not interpreted as BPMN, DMN, form, or RPA
    resources are stored as deployable generic resources in the engine.
    This is an atomic call, i.e. either all resources are deployed or none of them are.

    Args:
        body (CreateDeploymentData):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeploymentResult | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    *, client: AuthenticatedClient, body: CreateDeploymentData, **kwargs: Any
) -> DeploymentResult:
    """Deploy resources

     Deploys one or more resources, including BPMN processes, DMN decision models, forms, RPA resources,
    and generic files.
    A deployment can contain any file type. Files that are not interpreted as BPMN, DMN, form, or RPA
    resources are stored as deployable generic resources in the engine.
    This is an atomic call, i.e. either all resources are deployed or none of them are.

    Args:
        body (CreateDeploymentData):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        DeploymentResult"""
    try:
        response = await asyncio_detailed(client=client, body=body)
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "create_deployment"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_deployment",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_deployment",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="create_deployment"
        )
    assert response.parsed is not None
    return cast(DeploymentResult, response.parsed)
