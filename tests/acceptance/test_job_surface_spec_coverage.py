"""Spec-driven field coverage of the hand-written job surfaces (issue #563).

For every hand-written way a handler can complete, fail or throw a BPMN error for a job,
populate every property of the matching REST request schema (except ``jobLeaseToken``,
which the runtime injects) and assert the outgoing request carries all of them.

The property lists come from the bundled spec, so a property added to one of these
schemas later fails this test until the job surface supports it.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable
from unittest.mock import AsyncMock, MagicMock

import pytest

from camunda_orchestration_sdk.models.activated_job_result import ActivatedJobResult
from camunda_orchestration_sdk.models.job_activation_result import JobActivationResult
from camunda_orchestration_sdk.models.job_completion_request import JobCompletionRequest
from camunda_orchestration_sdk.models.job_completion_request_variables import (
    JobCompletionRequestVariables,
)
from camunda_orchestration_sdk.models.job_result_corrections import JobResultCorrections
from camunda_orchestration_sdk.models.job_result_user_task import JobResultUserTask
from camunda_orchestration_sdk.runtime.job_worker import (
    JobError,
    JobFailure,
    JobWorker,
    WorkerConfig,
)

SPEC = Path(__file__).resolve().parents[2] / "external-spec" / "bundled" / "rest-api.bundle.json"
RUNTIME_OWNED = {"jobLeaseToken"}
LEASE = "lease-token-1"


def _spec_properties(schema: str) -> set[str]:
    schemas = json.loads(SPEC.read_text())["components"]["schemas"]
    return set(schemas[schema]["properties"]) - RUNTIME_OWNED


# Sample value for every user-settable property, keyed by spec property name.
# A new spec property without an entry here fails the coverage check below.
FAIL_VALUES: dict[str, Any] = {
    "errorMessage": "boom",
    "retries": 7,
    "retryBackOff": 1500,
    "variables": {"failVar": 1},
}
ERROR_VALUES: dict[str, Any] = {
    "errorCode": "E_CODE",
    "errorMessage": "bpmn boom",
    "variables": {"errVar": 2},
}
COMPLETE_VALUES: dict[str, Any] = {
    "variables": {"doneVar": 3},
    "result": {
        "type": "userTask",
        "denied": False,
        "corrections": {"assignee": "someone"},
    },
    "businessId": "order-42",
}


def _raise_failure() -> None:
    v = FAIL_VALUES
    raise JobFailure(
        v["errorMessage"],
        retries=v["retries"],
        retry_back_off=v["retryBackOff"],
        variables=v["variables"],
    )


def _raise_error() -> None:
    v = ERROR_VALUES
    raise JobError(v["errorCode"], v["errorMessage"], variables=v["variables"])


def _completion() -> JobCompletionRequest:
    v = COMPLETE_VALUES
    return JobCompletionRequest(
        variables=JobCompletionRequestVariables.from_dict(v["variables"]),
        result=JobResultUserTask(
            type_="userTask",
            denied=False,
            corrections=JobResultCorrections(assignee="someone"),
        ),
        business_id=v["businessId"],
    )


SURFACES: dict[str, tuple[str, str, dict[str, Any], Callable[[], Any]]] = {
    # surface name: (spec schema, client method, expected values, handler body)
    "JobFailure": ("JobFailRequest", "fail_job", FAIL_VALUES, _raise_failure),
    "JobError": ("JobErrorRequest", "throw_job_error", ERROR_VALUES, _raise_error),
    "return JobCompletionRequest": (
        "JobCompletionRequest",
        "complete_job",
        COMPLETE_VALUES,
        _completion,
    ),
}


def _job() -> MagicMock:
    job = MagicMock(spec=ActivatedJobResult)
    job.job_key = 4242
    job.type_ = "t"
    job.process_instance_key = 1
    job.bpmn_process_id = "p"
    job.process_definition_version = 1
    job.process_definition_key = 2
    job.element_id = "e"
    job.element_instance_key = 3
    job.custom_headers = {}
    job.worker = "w"
    job.retries = 3
    job.deadline = 1234567890
    job.variables = None
    job.job_lease_token = LEASE
    return job


def _client() -> MagicMock:
    client = MagicMock()
    client.complete_job = AsyncMock()
    client.fail_job = AsyncMock()
    client.throw_job_error = AsyncMock()
    client.activate_jobs = AsyncMock(return_value=JobActivationResult(jobs=[]))
    return client


@pytest.mark.parametrize("surface", sorted(SURFACES))
def test_sample_values_cover_every_spec_property(surface: str) -> None:
    schema, _, values, _ = SURFACES[surface]
    assert set(values) == _spec_properties(schema), (
        f"{schema} properties in the spec differ from what the {surface} surface "
        "covers; add support for the new property to the job surface and this test"
    )


@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.asyncio
async def test_job_surface_forwards_every_spec_property(surface: str, strategy: str) -> None:
    _schema, method, values, body = SURFACES[surface]

    if strategy == "async":

        async def async_handler(job: Any) -> Any:
            return body()

        handler: Any = async_handler
    else:

        def sync_handler(job: Any) -> Any:
            return body()

        handler = sync_handler

    client = _client()
    worker = JobWorker(
        client,
        handler,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000, with_lease=True),
        execution_strategy="async" if strategy == "async" else "thread",
    )
    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    getattr(client, method).assert_called_once()
    sent = getattr(client, method).call_args.kwargs["data"].to_dict()
    assert sent == _expected_body(values), f"{surface} ({strategy})"


def _expected_body(values: dict[str, Any]) -> dict[str, Any]:
    return {**values, "jobLeaseToken": LEASE}


@pytest.mark.parametrize("strategy", ["async", "thread"])
@pytest.mark.parametrize("surface", sorted(SURFACES))
@pytest.mark.asyncio
async def test_job_client_helper_forwards_every_spec_property(
    surface: str, strategy: str
) -> None:
    """The handler's own ``job.client.<command>`` helper (async and sync) keeps every
    field value unchanged and adds only the lease token."""
    schema, method, values, _ = SURFACES[surface]
    from camunda_orchestration_sdk.models.job_error_request import JobErrorRequest
    from camunda_orchestration_sdk.models.job_fail_request import JobFailRequest

    model = {
        "JobFailRequest": JobFailRequest,
        "JobErrorRequest": JobErrorRequest,
        "JobCompletionRequest": JobCompletionRequest,
    }[schema]
    data = model.from_dict(json.loads(json.dumps(values)))

    client = _client()
    sync_client = MagicMock()
    if strategy == "async":

        async def async_handler(job: Any) -> None:
            await getattr(job.client, method)(job_key=job.job_key, data=data)

        handler: Any = async_handler
        target = client
    else:

        def sync_handler(job: Any) -> None:
            getattr(job.client, method)(job_key=job.job_key, data=data)

        handler = sync_handler
        target = sync_client

    worker = JobWorker(
        client,
        handler,
        WorkerConfig(job_type="t", job_timeout_milliseconds=1000, with_lease=True),
        execution_strategy="async" if strategy == "async" else "thread",
    )
    worker._sync_client = sync_client  # pyright: ignore[reportPrivateUsage]
    await worker._execute_job(_job())  # pyright: ignore[reportPrivateUsage]

    getattr(target, method).assert_called_once()
    sent = getattr(target, method).call_args.kwargs["data"].to_dict()
    assert sent == _expected_body(values), f"job.client.{method} ({strategy})"
