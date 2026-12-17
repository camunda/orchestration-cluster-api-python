from typing import Any
import httpx
from ...client import AuthenticatedClient, Client
from ...models.case_result import CaseResult
from ...models.problem_detail import ProblemDetail
from ...types import Response

def _get_kwargs(case_key: str) -> dict[str, Any]: ...
def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CaseResult | ProblemDetail | None: ...
def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CaseResult | ProblemDetail]: ...
def sync_detailed(
    case_key: str, *, client: AuthenticatedClient
) -> Response[CaseResult | ProblemDetail]: ...
def sync(
    case_key: str, *, client: AuthenticatedClient, **kwargs: Any
) -> CaseResult: ...
async def asyncio_detailed(
    case_key: str, *, client: AuthenticatedClient
) -> Response[CaseResult | ProblemDetail]: ...
async def asyncio(
    case_key: str, *, client: AuthenticatedClient, **kwargs: Any
) -> CaseResult: ...
