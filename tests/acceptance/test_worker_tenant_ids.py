"""Per-worker ``tenant_ids`` override of the client's default tenants (issue #32).

The assertions are on the activation body that reaches the transport, so they cover the
worker and the client's default ``tenantIds`` injection together.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient, WorkerConfig
from camunda_orchestration_sdk.models.job_activation_request import JobActivationRequest
from camunda_orchestration_sdk.models.job_activation_result import JobActivationResult
from camunda_orchestration_sdk.runtime.job_worker import JobWorker, resolve_worker_config

# (client environment, the client's default tenants)
CLIENT_DEFAULTS: list[tuple[dict[str, str], list[str]]] = [
    ({}, ["<default>"]),
    ({"CAMUNDA_TENANT_ID": "single"}, ["single"]),
    ({"CAMUNDA_TENANT_ID": "single", "CAMUNDA_TENANT_IDS": "many-a,many-b"}, ["many-a", "many-b"]),
]


@pytest.fixture(autouse=True)
def _clear_tenant_env(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    for key in ("CAMUNDA_TENANT_ID", "CAMUNDA_TENANT_IDS"):
        monkeypatch.delenv(key, raising=False)


def _transport(bodies: list[dict[str, Any]]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"jobs": []})

    return httpx.MockTransport(handler)


def _config(tenant_ids: list[str] | None) -> WorkerConfig:
    return WorkerConfig(job_type="t", job_timeout_milliseconds=1000, tenant_ids=tenant_ids)


def _worker(client: CamundaAsyncClient, tenant_ids: list[str] | None) -> JobWorker:
    return client.create_job_worker(_config(tenant_ids), lambda job: {}, auto_start=False)


async def _worker_request(tenant_ids: list[str] | None) -> JobActivationRequest:
    """The request a worker hands to ``activate_jobs``, before default-tenant injection."""
    client = MagicMock()
    client.activate_jobs = AsyncMock(return_value=JobActivationResult(jobs=[]))
    await JobWorker(client, lambda job: {}, _config(tenant_ids))._poll_for_jobs()  # pyright: ignore[reportPrivateUsage]
    return client.activate_jobs.call_args.kwargs["data"]


@pytest.mark.parametrize("env,default", CLIENT_DEFAULTS)
@pytest.mark.parametrize("tenant_ids", [None, [], ["x"], ["x", "y"]])
@pytest.mark.asyncio
async def test_worker_activation_body(
    monkeypatch: pytest.MonkeyPatch,
    env: dict[str, str],
    default: list[str],
    tenant_ids: list[str] | None,
) -> None:
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    expected = tenant_ids or default

    bodies: list[dict[str, Any]] = []
    async with CamundaAsyncClient(httpx_args={"transport": _transport(bodies)}) as client:
        await _worker(client, tenant_ids)._poll_for_jobs()  # pyright: ignore[reportPrivateUsage]
    assert [b["tenantIds"] for b in bodies] == [expected]

    # Workers exist only on the async client. The sync client must resolve the same
    # activation request to the same tenants.
    sync_bodies: list[dict[str, Any]] = []
    with CamundaClient(httpx_args={"transport": _transport(sync_bodies)}) as sync_client:
        sync_client.activate_jobs(data=await _worker_request(tenant_ids))
    assert sync_bodies[0]["tenantIds"] == expected


@pytest.mark.asyncio
async def test_empty_list_matches_a_direct_activate_jobs_call(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CAMUNDA_TENANT_IDS", "many-a,many-b")
    bodies: list[dict[str, Any]] = []
    async with CamundaAsyncClient(httpx_args={"transport": _transport(bodies)}) as client:
        await _worker(client, [])._poll_for_jobs()  # pyright: ignore[reportPrivateUsage]
        await client.activate_jobs(
            data=JobActivationRequest(type_="t", timeout=1000, max_jobs_to_activate=1, tenant_ids=[])
        )
    assert bodies[0]["tenantIds"] == bodies[1]["tenantIds"] == ["many-a", "many-b"]


@pytest.mark.asyncio
async def test_workers_on_one_client_use_their_own_tenants(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CAMUNDA_TENANT_ID", "client-default")
    bodies: list[dict[str, Any]] = []
    async with CamundaAsyncClient(httpx_args={"transport": _transport(bodies)}) as client:
        workers = [_worker(client, ids) for ids in (["a"], ["b", "c"], None)]
        for worker in [*workers, *workers]:  # twice: a poll must not leak into the next
            await worker._poll_for_jobs()  # pyright: ignore[reportPrivateUsage]
    assert [b["tenantIds"] for b in bodies] == [["a"], ["b", "c"], ["client-default"]] * 2


def test_every_worker_config_field_survives_resolution() -> None:
    """Class guard: both config copies list fields by hand, so a new field can be dropped."""
    values: dict[str, Any] = {
        "job_type": "t",
        "job_timeout_milliseconds": 1234,
        "request_timeout_milliseconds": 5678,
        "max_concurrent_jobs": 3,
        "fetch_variables": ["v"],
        "worker_name": "w",
        "with_lease": True,
        "job_command_retry_unfenced_fail_and_error": "within-lease",
        "job_command_retry_lease_margin_ms": 99,
        "tenant_ids": ["x"],
        "tenant_filter": "ASSIGNED",
    }
    assert set(values) == {f.name for f in dataclasses.fields(WorkerConfig)}
    resolved = resolve_worker_config(WorkerConfig(**values), MagicMock())
    assert dataclasses.asdict(resolved) == values
    assert dataclasses.asdict(JobWorker(MagicMock(), lambda job: {}, resolved).config) == values


def test_worker_config_field_order_is_append_only() -> None:
    """Positional construction of the earlier fields keeps working: new fields go last."""
    assert [f.name for f in dataclasses.fields(WorkerConfig)] == [
        "job_type",
        "job_timeout_milliseconds",
        "request_timeout_milliseconds",
        "max_concurrent_jobs",
        "fetch_variables",
        "worker_name",
        "with_lease",
        "job_command_retry_unfenced_fail_and_error",
        "job_command_retry_lease_margin_ms",
        "tenant_ids",
        "tenant_filter",
    ]
