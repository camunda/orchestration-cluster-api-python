from typing import Any
import httpx
from ...client import AuthenticatedClient, Client
from ...models.case_search_query import CaseSearchQuery
from ...models.case_search_query_result import CaseSearchQueryResult
from ...models.problem_detail import ProblemDetail
from ...types import UNSET, Response, Unset

def _get_kwargs(*, body: CaseSearchQuery | Unset = UNSET) -> dict[str, Any]: ...
def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CaseSearchQueryResult | ProblemDetail | None: ...
def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CaseSearchQueryResult | ProblemDetail]: ...
def sync_detailed(
    *, client: AuthenticatedClient, body: CaseSearchQuery | Unset = UNSET
) -> Response[CaseSearchQueryResult | ProblemDetail]: ...
def sync(
    *, client: AuthenticatedClient, body: CaseSearchQuery | Unset = UNSET, **kwargs: Any
) -> CaseSearchQueryResult: ...
async def asyncio_detailed(
    *, client: AuthenticatedClient, body: CaseSearchQuery | Unset = UNSET
) -> Response[CaseSearchQueryResult | ProblemDetail]: ...
async def asyncio(
    *, client: AuthenticatedClient, body: CaseSearchQuery | Unset = UNSET, **kwargs: Any
) -> CaseSearchQueryResult: ...
