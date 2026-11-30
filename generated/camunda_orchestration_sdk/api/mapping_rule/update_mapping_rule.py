from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.mapping_rule_update_request import MappingRuleUpdateRequest
from ...models.mapping_rule_update_result import MappingRuleUpdateResult
from ...models.problem_detail import ProblemDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    mapping_rule_id: str, *, body: MappingRuleUpdateRequest | Unset = UNSET
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/mapping-rules/{mapping_rule_id}".format(
            mapping_rule_id=quote(str(mapping_rule_id), safe="")
        ),
    }
    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()
    headers["Content-Type"] = "application/json"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> MappingRuleUpdateResult | ProblemDetail | None:
    if response.status_code == 200:
        response_200 = MappingRuleUpdateResult.from_dict(response.json())
        return response_200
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
) -> Response[MappingRuleUpdateResult | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    mapping_rule_id: str,
    *,
    client: AuthenticatedClient,
    body: MappingRuleUpdateRequest | Unset = UNSET,
) -> Response[MappingRuleUpdateResult | ProblemDetail]:
    """Update mapping rule

     Update a mapping rule.

    Args:
        mapping_rule_id (str): The unique identifier of a mapping rule. Example: my-mapping-rule.
        body (MappingRuleUpdateRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MappingRuleUpdateResult | ProblemDetail]
    """
    kwargs = _get_kwargs(mapping_rule_id=mapping_rule_id, body=body)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    mapping_rule_id: str,
    *,
    client: AuthenticatedClient,
    body: MappingRuleUpdateRequest | Unset = UNSET,
    **kwargs: Any,
) -> MappingRuleUpdateResult:
    """Update mapping rule

     Update a mapping rule.

    Args:
        mapping_rule_id (str): The unique identifier of a mapping rule. Example: my-mapping-rule.
        body (MappingRuleUpdateRequest | Unset):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.ForbiddenError: If the response status code is 403. The request to update a mapping rule was denied. More details are provided in the response body.
        errors.NotFoundError: If the response status code is 404. The request to update a mapping rule was denied.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        MappingRuleUpdateResult"""
    try:
        response = sync_detailed(
            mapping_rule_id=mapping_rule_id, client=client, body=body
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "update_mapping_rule"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="update_mapping_rule"
        )
    assert response.parsed is not None
    return cast(MappingRuleUpdateResult, response.parsed)


async def asyncio_detailed(
    mapping_rule_id: str,
    *,
    client: AuthenticatedClient,
    body: MappingRuleUpdateRequest | Unset = UNSET,
) -> Response[MappingRuleUpdateResult | ProblemDetail]:
    """Update mapping rule

     Update a mapping rule.

    Args:
        mapping_rule_id (str): The unique identifier of a mapping rule. Example: my-mapping-rule.
        body (MappingRuleUpdateRequest | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MappingRuleUpdateResult | ProblemDetail]
    """
    kwargs = _get_kwargs(mapping_rule_id=mapping_rule_id, body=body)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    mapping_rule_id: str,
    *,
    client: AuthenticatedClient,
    body: MappingRuleUpdateRequest | Unset = UNSET,
    **kwargs: Any,
) -> MappingRuleUpdateResult:
    """Update mapping rule

     Update a mapping rule.

    Args:
        mapping_rule_id (str): The unique identifier of a mapping rule. Example: my-mapping-rule.
        body (MappingRuleUpdateRequest | Unset):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.ForbiddenError: If the response status code is 403. The request to update a mapping rule was denied. More details are provided in the response body.
        errors.NotFoundError: If the response status code is 404. The request to update a mapping rule was denied.
        errors.InternalServerErrorError: If the response status code is 500. An internal error occurred while processing the request.
        errors.ServiceUnavailableError: If the response status code is 503. The service is currently unavailable. This may happen only on some requests where the system creates backpressure to prevent the server's compute resources from being exhausted, avoiding more severe failures. In this case, the title of the error object contains `RESOURCE_EXHAUSTED`. Clients are recommended to eventually retry those requests after a backoff period. You can learn more about the backpressure mechanism here: https://docs.camunda.io/docs/components/zeebe/technical-concepts/internal-processing/#handling-backpressure .
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        MappingRuleUpdateResult"""
    try:
        response = await asyncio_detailed(
            mapping_rule_id=mapping_rule_id, client=client, body=body
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "update_mapping_rule"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 403:
            raise errors.ForbiddenError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 404:
            raise errors.NotFoundError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 500:
            raise errors.InternalServerErrorError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        if response.status_code == 503:
            raise errors.ServiceUnavailableError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="update_mapping_rule",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="update_mapping_rule"
        )
    assert response.parsed is not None
    return cast(MappingRuleUpdateResult, response.parsed)
