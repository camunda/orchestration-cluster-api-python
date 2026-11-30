from http import HTTPStatus
from typing import Any, cast
import httpx
from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_document_data import CreateDocumentData
from ...models.document_reference import DocumentReference
from ...models.problem_detail import ProblemDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: CreateDocumentData,
    store_id: str | Unset = UNSET,
    document_id: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    params: dict[str, Any] = {}
    params["storeId"] = store_id
    params["documentId"] = document_id
    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}
    _kwargs: dict[str, Any] = {"method": "post", "url": "/documents", "params": params}
    _kwargs["files"] = body.to_multipart()
    headers["Content-Type"] = "multipart/form-data; boundary=+++"
    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DocumentReference | ProblemDetail | None:
    if response.status_code == 201:
        response_201 = DocumentReference.from_dict(response.json())
        return response_201
    if response.status_code == 400:
        try:
            response_400 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_400
    if response.status_code == 415:
        try:
            response_415 = ProblemDetail.from_dict(response.json())
        except Exception:  # undecodable error body: keep the status
            return None
        return response_415
    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DocumentReference | ProblemDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateDocumentData,
    store_id: str | Unset = UNSET,
    document_id: str | Unset = UNSET,
) -> Response[DocumentReference | ProblemDetail]:
    """Upload document

     Upload a document to the Camunda 8 cluster.

    Note that this is currently supported for document stores of type: AWS, Azure, GCP, in-memory (non-
    production), local (non-production)

    Args:
        store_id (str | Unset):
        document_id (str | Unset): Document Id that uniquely identifies a document.
        body (CreateDocumentData):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DocumentReference | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body, store_id=store_id, document_id=document_id)
    response = client.get_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: CreateDocumentData,
    store_id: str | Unset = UNSET,
    document_id: str | Unset = UNSET,
    **kwargs: Any,
) -> DocumentReference:
    """Upload document

     Upload a document to the Camunda 8 cluster.

    Note that this is currently supported for document stores of type: AWS, Azure, GCP, in-memory (non-
    production), local (non-production)

    Args:
        store_id (str | Unset):
        document_id (str | Unset): Document Id that uniquely identifies a document.
        body (CreateDocumentData):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnsupportedMediaTypeError: If the response status code is 415. The server cannot process the request because the media type (Content-Type) of the request payload is not supported by the server for the requested resource and method.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        DocumentReference"""
    try:
        response = sync_detailed(
            client=client, body=body, store_id=store_id, document_id=document_id
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "create_document"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_document",
            )
        if response.status_code == 415:
            raise errors.UnsupportedMediaTypeError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_document",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="create_document"
        )
    assert response.parsed is not None
    return cast(DocumentReference, response.parsed)


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: CreateDocumentData,
    store_id: str | Unset = UNSET,
    document_id: str | Unset = UNSET,
) -> Response[DocumentReference | ProblemDetail]:
    """Upload document

     Upload a document to the Camunda 8 cluster.

    Note that this is currently supported for document stores of type: AWS, Azure, GCP, in-memory (non-
    production), local (non-production)

    Args:
        store_id (str | Unset):
        document_id (str | Unset): Document Id that uniquely identifies a document.
        body (CreateDocumentData):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DocumentReference | ProblemDetail]
    """
    kwargs = _get_kwargs(body=body, store_id=store_id, document_id=document_id)
    response = await client.get_async_httpx_client().request(**kwargs)
    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: CreateDocumentData,
    store_id: str | Unset = UNSET,
    document_id: str | Unset = UNSET,
    **kwargs: Any,
) -> DocumentReference:
    """Upload document

     Upload a document to the Camunda 8 cluster.

    Note that this is currently supported for document stores of type: AWS, Azure, GCP, in-memory (non-
    production), local (non-production)

    Args:
        store_id (str | Unset):
        document_id (str | Unset): Document Id that uniquely identifies a document.
        body (CreateDocumentData):

    Raises:
        errors.BadRequestError: If the response status code is 400. The provided data is not valid.
        errors.UnsupportedMediaTypeError: If the response status code is 415. The server cannot process the request because the media type (Content-Type) of the request payload is not supported by the server for the requested resource and method.
        errors.UnexpectedStatus: If the response status code is not documented.
        httpx.TimeoutException: If the request takes longer than Client.timeout.
    Returns:
        DocumentReference"""
    try:
        response = await asyncio_detailed(
            client=client, body=body, store_id=store_id, document_id=document_id
        )
    except errors.UnexpectedStatus as e:
        if e.operation_id is None:
            e.operation_id = "create_document"
        raise
    if response.status_code < 200 or response.status_code >= 300:
        if response.status_code == 400:
            raise errors.BadRequestError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_document",
            )
        if response.status_code == 415:
            raise errors.UnsupportedMediaTypeError(
                status_code=response.status_code,
                content=response.content,
                parsed=cast(ProblemDetail, response.parsed),
                operation_id="create_document",
            )
        raise errors.UnexpectedStatus(
            response.status_code, response.content, operation_id="create_document"
        )
    assert response.parsed is not None
    return cast(DocumentReference, response.parsed)
