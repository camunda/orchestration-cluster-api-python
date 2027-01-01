"""``WorkerConfig.tenant_filter`` and spec-driven coverage of job activation (issue #730).

The assertions are on the activation body that reaches the transport, for a worker created
with ``create_job_worker``. The property list comes from the bundled spec, so a property
added to ``JobActivationRequest`` later fails until the worker can send it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

import httpx
import pytest

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    JobActivationRequestTenantFilter,
    WorkerConfig,
)

SPEC = Path(__file__).resolve().parents[2] / "external-spec" / "bundled" / "rest-api.bundle.json"


@pytest.fixture(autouse=True)
def _clear_tenant_env(monkeypatch: pytest.MonkeyPatch) -> None:  # pyright: ignore[reportUnusedFunction]
    for key in ("CAMUNDA_TENANT_ID", "CAMUNDA_TENANT_IDS"):
        monkeypatch.delenv(key, raising=False)


async def _activation_body(config: WorkerConfig) -> dict[str, Any]:
    bodies: list[dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"jobs": []})

    async with CamundaAsyncClient(httpx_args={"transport": httpx.MockTransport(handler)}) as client:
        worker = client.create_job_worker(config, lambda job: {}, auto_start=False)
        await worker._poll_for_jobs()  # pyright: ignore[reportPrivateUsage]
    assert len(bodies) == 1
    return bodies[0]


@pytest.mark.asyncio
async def test_worker_can_send_every_activation_property() -> None:
    body = await _activation_body(
        WorkerConfig(
            job_type="t",
            job_timeout_milliseconds=1234,
            request_timeout_milliseconds=5678,
            max_concurrent_jobs=3,
            fetch_variables=["v"],
            worker_name="w",
            with_lease=True,
            tenant_ids=["x"],
            tenant_filter=JobActivationRequestTenantFilter.ASSIGNED,
        )
    )
    assert body == {
        "type": "t",
        "timeout": 1234,
        "requestTimeout": 5678,
        "maxJobsToActivate": 3,
        "fetchVariable": ["v"],
        "worker": "w",
        "withLease": True,
        "tenantIds": ["x"],
        "tenantFilter": "ASSIGNED",
    }
    schemas = json.loads(SPEC.read_text())["components"]["schemas"]
    assert set(body) == set(schemas["JobActivationRequest"]["properties"]), (
        "JobActivationRequest properties in the spec differ from what a job worker sends; "
        "add an option for the new property to WorkerConfig and this test"
    )


@pytest.mark.parametrize("tenant_filter", ["ASSIGNED", JobActivationRequestTenantFilter.ASSIGNED])
@pytest.mark.asyncio
async def test_assigned_sends_no_default_tenants(
    monkeypatch: pytest.MonkeyPatch,
    tenant_filter: JobActivationRequestTenantFilter | Literal["ASSIGNED"],
) -> None:
    monkeypatch.setenv("CAMUNDA_TENANT_IDS", "many-a,many-b")
    body = await _activation_body(
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000, tenant_filter=tenant_filter)
    )
    assert body["tenantFilter"] == "ASSIGNED"
    assert "tenantIds" not in body


@pytest.mark.asyncio
async def test_provided_keeps_the_default_tenants() -> None:
    body = await _activation_body(
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000, tenant_filter="PROVIDED")
    )
    assert body["tenantFilter"] == "PROVIDED"
    assert body["tenantIds"] == ["<default>"]


@pytest.mark.asyncio
async def test_unset_filter_is_not_sent() -> None:
    """Servers before 8.9 do not know the property."""
    body = await _activation_body(WorkerConfig(job_type="t", job_timeout_milliseconds=1000))
    assert "tenantFilter" not in body


@pytest.mark.asyncio
async def test_invalid_filter_is_rejected_when_the_worker_is_created() -> None:
    invalid: Any = "assigned"
    config = WorkerConfig(job_type="t", job_timeout_milliseconds=1000, tenant_filter=invalid)
    async with CamundaAsyncClient() as client:
        with pytest.raises(ValueError, match="tenant_filter must be 'PROVIDED' or 'ASSIGNED'"):
            client.create_job_worker(config, lambda job: {}, auto_start=False)
