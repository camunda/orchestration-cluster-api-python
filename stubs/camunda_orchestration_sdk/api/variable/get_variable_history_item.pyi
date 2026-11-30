from typing import Any
import httpx
from ...client import AuthenticatedClient, Client
from ...models.problem_detail import ProblemDetail
from ...models.variable_history_item_result import VariableHistoryItemResult
from ...types import Response

def _get_kwargs(variable_history_item_key: str) -> dict[str, Any]: ...
def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ProblemDetail | VariableHistoryItemResult | None: ...
def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ProblemDetail | VariableHistoryItemResult]: ...
def sync_detailed(
    variable_history_item_key: str, *, client: AuthenticatedClient
) -> Response[ProblemDetail | VariableHistoryItemResult]: ...
def sync(
    variable_history_item_key: str, *, client: AuthenticatedClient, **kwargs: Any
) -> VariableHistoryItemResult: ...
async def asyncio_detailed(
    variable_history_item_key: str, *, client: AuthenticatedClient
) -> Response[ProblemDetail | VariableHistoryItemResult]: ...
async def asyncio(
    variable_history_item_key: str, *, client: AuthenticatedClient, **kwargs: Any
) -> VariableHistoryItemResult: ...
