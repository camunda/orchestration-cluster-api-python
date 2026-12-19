"""Acceptance tests for the CAMUNDA_HTTP_MAX_CONNECTIONS configuration key.

Covers the full defect class: the key must resolve from the environment (and
from explicit configuration), validate as a positive integer, and be applied as
an ``httpx.Limits`` pool cap when the SDK builds its httpx clients — for both
the sync and the async client — while an explicit ``limits`` entry in
``httpx_args`` always takes precedence.
"""

import httpx
import pytest
from pydantic import ValidationError


@pytest.fixture(autouse=True)
def _clear_camunda_env(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    """Acceptance tests must not depend on the developer shell environment."""

    for key in (
        "CAMUNDA_REST_ADDRESS",
        "ZEEBE_REST_ADDRESS",
        "CAMUNDA_AUTH_STRATEGY",
        "CAMUNDA_CLIENT_ID",
        "CAMUNDA_CLIENT_SECRET",
        "CAMUNDA_BASIC_AUTH_USERNAME",
        "CAMUNDA_BASIC_AUTH_PASSWORD",
        "CAMUNDA_HTTP_MAX_CONNECTIONS",
        "CAMUNDA_WORKER_MAX_CONCURRENT_JOBS",
    ):
        monkeypatch.delenv(key, raising=False)


def _pool_limits(
    httpx_client: httpx.Client | httpx.AsyncClient,
) -> tuple[int | None, int | None]:
    """Read (max_connections, max_keepalive_connections) off the httpx transport pool."""

    transport = getattr(httpx_client, "_transport", None)
    # The async client wraps its transport in the SDK's pool-admission bound.
    transport = getattr(transport, "inner", transport)
    pool = getattr(transport, "_pool", None)
    if pool is None:
        return None, None
    return (
        getattr(pool, "_max_connections", None),
        getattr(pool, "_max_keepalive_connections", None),
    )


def test_max_connections_resolves_from_environment(monkeypatch: pytest.MonkeyPatch):
    from camunda_orchestration_sdk import CamundaClient

    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", "25")

    client = CamundaClient()

    assert client.configuration.CAMUNDA_HTTP_MAX_CONNECTIONS == 25


def test_max_connections_resolves_from_explicit_configuration():
    from camunda_orchestration_sdk import CamundaClient

    client = CamundaClient(configuration={"CAMUNDA_HTTP_MAX_CONNECTIONS": "15"})

    assert client.configuration.CAMUNDA_HTTP_MAX_CONNECTIONS == 15


def test_max_connections_defaults_to_none():
    from camunda_orchestration_sdk import CamundaClient

    client = CamundaClient()

    assert client.configuration.CAMUNDA_HTTP_MAX_CONNECTIONS is None


@pytest.mark.parametrize("value", ["0", "-5", "not-a-number"])
def test_max_connections_rejects_invalid_values(
    monkeypatch: pytest.MonkeyPatch, value: str
):
    from camunda_orchestration_sdk import CamundaClient

    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", value)

    with pytest.raises(ValidationError):
        CamundaClient()


def test_max_connections_applies_limits_to_sync_client(monkeypatch: pytest.MonkeyPatch):
    from camunda_orchestration_sdk import CamundaClient

    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", "20")

    client = CamundaClient()
    httpx_client = client.client.get_httpx_client()

    assert _pool_limits(httpx_client) == (20, 20)


def test_max_connections_applies_limits_to_async_client(monkeypatch: pytest.MonkeyPatch):
    from camunda_orchestration_sdk import CamundaAsyncClient

    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", "20")

    client = CamundaAsyncClient()
    httpx_client = client.client.get_async_httpx_client()

    assert _pool_limits(httpx_client) == (20, 20)


def test_explicit_httpx_args_limits_take_precedence(monkeypatch: pytest.MonkeyPatch):
    from camunda_orchestration_sdk import CamundaClient

    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", "20")
    explicit_limits = httpx.Limits(max_connections=7, max_keepalive_connections=3)

    client = CamundaClient(httpx_args={"limits": explicit_limits})
    httpx_client = client.client.get_httpx_client()

    assert _pool_limits(httpx_client) == (7, 3)


def test_explicit_httpx_args_limits_take_precedence_async(
    monkeypatch: pytest.MonkeyPatch,
):
    from camunda_orchestration_sdk import CamundaAsyncClient

    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", "20")
    explicit_limits = httpx.Limits(max_connections=7, max_keepalive_connections=3)

    client = CamundaAsyncClient(httpx_args={"limits": explicit_limits})
    httpx_client = client.client.get_async_httpx_client()

    assert _pool_limits(httpx_client) == (7, 3)


def test_no_limits_injected_when_unset():
    from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient

    # httpx defaults apply when the key is unset, for both clients.
    assert _pool_limits(CamundaClient().client.get_httpx_client()) == (100, 20)
    assert _pool_limits(CamundaAsyncClient().client.get_async_httpx_client()) == (100, 20)


# --- Default pool size from the configured concurrency (issue #655) ---------


def _admission_capacity(httpx_client: httpx.AsyncClient) -> int | None:
    admission = getattr(getattr(httpx_client, "_transport", None), "admission", None)
    return getattr(admission, "capacity", None)


def test_async_pool_defaults_to_configured_concurrency(
    monkeypatch: pytest.MonkeyPatch,
):
    from camunda_orchestration_sdk import CamundaAsyncClient

    monkeypatch.setenv("CAMUNDA_WORKER_MAX_CONCURRENT_JOBS", "32")

    httpx_client = CamundaAsyncClient().client.get_async_httpx_client()

    # Pool size and admission bound follow the concurrency plus one slot for
    # the activation long poll; keep-alive stays at httpx's default.
    assert _pool_limits(httpx_client) == (33, 20)
    assert _admission_capacity(httpx_client) == 33


def test_async_pool_concurrency_default_from_explicit_configuration():
    from camunda_orchestration_sdk import CamundaAsyncClient

    client = CamundaAsyncClient(
        configuration={"CAMUNDA_WORKER_MAX_CONCURRENT_JOBS": "8"}
    )
    httpx_client = client.client.get_async_httpx_client()

    # httpcore clamps keep-alive to the pool size when the pool is smaller.
    assert _pool_limits(httpx_client) == (9, 9)
    assert _admission_capacity(httpx_client) == 9


def test_http_max_connections_wins_over_concurrency_default(
    monkeypatch: pytest.MonkeyPatch,
):
    from camunda_orchestration_sdk import CamundaAsyncClient

    monkeypatch.setenv("CAMUNDA_WORKER_MAX_CONCURRENT_JOBS", "32")
    monkeypatch.setenv("CAMUNDA_HTTP_MAX_CONNECTIONS", "12")

    httpx_client = CamundaAsyncClient().client.get_async_httpx_client()

    assert _pool_limits(httpx_client) == (12, 12)
    assert _admission_capacity(httpx_client) == 12


def test_explicit_limits_win_over_concurrency_default(
    monkeypatch: pytest.MonkeyPatch,
):
    from camunda_orchestration_sdk import CamundaAsyncClient

    monkeypatch.setenv("CAMUNDA_WORKER_MAX_CONCURRENT_JOBS", "32")
    explicit_limits = httpx.Limits(max_connections=7, max_keepalive_connections=3)

    client = CamundaAsyncClient(httpx_args={"limits": explicit_limits})
    httpx_client = client.client.get_async_httpx_client()

    assert _pool_limits(httpx_client) == (7, 3)


def test_concurrency_default_leaves_sync_client_unchanged(
    monkeypatch: pytest.MonkeyPatch,
):
    from camunda_orchestration_sdk import CamundaClient

    monkeypatch.setenv("CAMUNDA_WORKER_MAX_CONCURRENT_JOBS", "32")

    assert _pool_limits(CamundaClient().client.get_httpx_client()) == (100, 20)


def test_apply_http_max_connections_precedence():
    from camunda_orchestration_sdk.runtime.http_limits import (
        apply_http_max_connections,
    )

    assert apply_http_max_connections(None, None, None) == {}
    limits = apply_http_max_connections(None, None, 5)["limits"]
    assert (limits.max_connections, limits.max_keepalive_connections) == (6, 20)
    limits = apply_http_max_connections(None, 9, 5)["limits"]
    assert (limits.max_connections, limits.max_keepalive_connections) == (9, 9)
    explicit = httpx.Limits(max_connections=3)
    assert apply_http_max_connections({"limits": explicit}, 9, 5)["limits"] is explicit


@pytest.mark.parametrize("concurrency", [1, 2, 8, 32])
def test_concurrency_default_reserves_a_slot_beyond_the_activation_poll(
    concurrency: int,
):
    """The activation long poll holds one permit for the whole poll.

    The concurrency-sized default must leave ``concurrency`` further permits,
    so the worker's job completions (and, at concurrency 1, any other request
    on the client) never queue behind its own long poll.
    """
    from camunda_orchestration_sdk import CamundaAsyncClient

    client = CamundaAsyncClient(
        configuration={"CAMUNDA_WORKER_MAX_CONCURRENT_JOBS": str(concurrency)}
    )
    capacity = _admission_capacity(client.client.get_async_httpx_client())

    long_poll_permits = 1
    assert capacity is not None
    assert capacity - long_poll_permits >= concurrency
