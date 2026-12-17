"""Initiating calls fail fast on 429 / 503 (issue #635, Ada contract #99).

``create_process_instance``, ``create_deployment``, ``publish_message`` and
``broadcast_signal`` are sent once on 429 / 503 and raise the typed ``BackpressureError``
(rows ``initiate.fail-fast`` / ``initiate.retry-backpressure``). With
``CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE`` on they retry within the HTTP retry budget
and raise ``BackpressureError`` once it is spent. Non-initiating calls keep retrying.
"""

from __future__ import annotations

import ast
import io
from pathlib import Path
from typing import Any, Callable

import httpx
import pytest

from camunda_orchestration_sdk import CamundaAsyncClient, CamundaClient, errors
from camunda_orchestration_sdk.models.create_deployment_data import CreateDeploymentData
from camunda_orchestration_sdk.models.message_publication_request import (
    MessagePublicationRequest,
)
from camunda_orchestration_sdk.models.process_creation_by_id import ProcessCreationById
from camunda_orchestration_sdk.models.signal_broadcast_request import (
    SignalBroadcastRequest,
)
from camunda_orchestration_sdk.runtime.clock import ManualClock
from camunda_orchestration_sdk.runtime.configuration_resolver import (
    CamundaSdkConfigPartial,
)
from camunda_orchestration_sdk.runtime.http_retry import (
    INITIATING_METHODS,
    BackpressureError,
)
from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId
from camunda_orchestration_sdk.types import File

_CLIENT_PY = (
    Path(__file__).resolve().parents[2]
    / "generated"
    / "camunda_orchestration_sdk"
    / "client.py"
)

_CREATED = {
    "processDefinitionId": "p",
    "processDefinitionVersion": 1,
    "tenantId": "<default>",
    "variables": {},
    "processDefinitionKey": "1",
    "processInstanceKey": "2",
    "tags": [],
    "businessId": None,
}


def _problem(code: int) -> httpx.Response:
    return httpx.Response(
        code,
        json={
            "type": "about:blank",
            "title": "x",
            "status": code,
            "detail": "x",
            "instance": "/",
        },
    )


class _Script:
    def __init__(self, suffix: str, script: list[int], ok: dict[str, Any]) -> None:
        self.suffix, self.script, self.ok, self.hits = suffix, script, ok, 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if not request.url.path.endswith(self.suffix):
            return httpx.Response(204)
        code = self.script[min(self.hits, len(self.script) - 1)]
        self.hits += 1
        return httpx.Response(200, json=self.ok) if code == 200 else _problem(code)


def _config(opt_in: bool | None) -> CamundaSdkConfigPartial:
    cfg: CamundaSdkConfigPartial = {
        "CAMUNDA_REST_ADDRESS": "http://api.local/v2",
        "CAMUNDA_SDK_HTTP_RETRY_MAX_ATTEMPTS": "3",
    }
    if opt_in is not None:
        cfg["CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE"] = "true" if opt_in else "false"
    return cfg


# (method, path suffix, success body, kwargs factory)
_OPS: list[tuple[str, str, dict[str, Any], Callable[[], dict[str, Any]]]] = [
    (
        "create_process_instance",
        "/process-instances",
        _CREATED,
        lambda: {
            "data": ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        },
    ),
    (
        "publish_message",
        "/messages/publication",
        {"messageKey": "1", "tenantId": "<default>"},
        lambda: {"data": MessagePublicationRequest(name="m", correlation_key="c")},
    ),
    (
        "broadcast_signal",
        "/signals/broadcast",
        {"signalKey": "1", "tenantId": "<default>"},
        lambda: {"data": SignalBroadcastRequest(signal_name="s")},
    ),
    (
        "create_deployment",
        "/deployments",
        {"deploymentKey": "1", "tenantId": "<default>", "deployments": []},
        lambda: {
            "data": CreateDeploymentData(
                resources=[File(payload=io.BytesIO(b"x"), file_name="a.bpmn")]
            )
        },
    ),
]
_IDS = [op[0] for op in _OPS]


def test_initiating_set_matches_the_contract() -> None:
    assert INITIATING_METHODS == {op[0] for op in _OPS}


@pytest.mark.parametrize("opt_in", [None, False])
@pytest.mark.parametrize("code", [429, 503])
@pytest.mark.parametrize(("method", "suffix", "ok", "kwargs"), _OPS, ids=_IDS)
def test_default_sends_once_and_raises_backpressure_error_sync(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
    code: int,
    opt_in: bool | None,
) -> None:
    script = _Script(suffix, [code, 200], ok)
    client = CamundaClient(
        configuration=_config(opt_in),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(BackpressureError) as info:
        getattr(client, method)(**kwargs())
    assert script.hits == 1
    assert info.value.status_code == code
    assert info.value.attempts == 1
    assert info.value.operation_id == method
    assert isinstance(info.value.__cause__, (errors.ApiError, errors.UnexpectedStatus))


@pytest.mark.asyncio
@pytest.mark.parametrize("code", [429, 503])
@pytest.mark.parametrize(("method", "suffix", "ok", "kwargs"), _OPS, ids=_IDS)
async def test_default_sends_once_and_raises_backpressure_error_async(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
    code: int,
) -> None:
    script = _Script(suffix, [code, 200], ok)
    client = CamundaAsyncClient(
        configuration=_config(None),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(BackpressureError):
        await getattr(client, method)(**kwargs())
    assert script.hits == 1


# create_deployment uploads a one-shot stream, so it always gets exactly one attempt.
_REPLAYABLE = [op for op in _OPS if op[0] != "create_deployment"]


@pytest.mark.parametrize("code", [429, 503])
@pytest.mark.parametrize(
    ("method", "suffix", "ok", "kwargs"), _REPLAYABLE, ids=[o[0] for o in _REPLAYABLE]
)
def test_opt_in_retries_and_succeeds_sync(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
    code: int,
) -> None:
    script = _Script(suffix, [code, code, 200], ok)
    client = CamundaClient(
        configuration=_config(True),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    getattr(client, method)(**kwargs())
    assert script.hits == 3


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "suffix", "ok", "kwargs"), _REPLAYABLE, ids=[o[0] for o in _REPLAYABLE]
)
async def test_opt_in_retries_and_succeeds_async(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
) -> None:
    script = _Script(suffix, [503, 429, 200], ok)
    client = CamundaAsyncClient(
        configuration=_config(True),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    await getattr(client, method)(**kwargs())
    assert script.hits == 3


@pytest.mark.parametrize(
    ("method", "suffix", "ok", "kwargs"), _REPLAYABLE, ids=[o[0] for o in _REPLAYABLE]
)
def test_opt_in_exhausted_raises_backpressure_error(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
) -> None:
    script = _Script(suffix, [503], ok)
    client = CamundaClient(
        configuration=_config(True),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises(BackpressureError) as info:
        getattr(client, method)(**kwargs())
    assert script.hits == 3
    assert info.value.attempts == 3


def test_opt_in_reads_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CAMUNDA_SDK_INITIATION_RETRY_BACKPRESSURE", "on")
    script = _Script("/process-instances", [429, 200], _CREATED)
    client = CamundaClient(
        configuration={"CAMUNDA_REST_ADDRESS": "http://api.local/v2"},
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    client.create_process_instance(
        data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
    )
    assert script.hits == 2


@pytest.mark.parametrize("code", [500, 502, 504, 400])
def test_other_statuses_are_unchanged(code: int) -> None:
    script = _Script("/process-instances", [code, 200], _CREATED)
    client = CamundaClient(
        configuration=_config(None),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    with pytest.raises((errors.ApiError, errors.UnexpectedStatus)) as info:
        client.create_process_instance(
            data=ProcessCreationById(process_definition_id=ProcessDefinitionId("p"))
        )
    assert not isinstance(info.value, BackpressureError)
    assert script.hits == 1


def test_non_initiating_call_still_retries_backpressure_by_default() -> None:
    script = _Script(
        "/correlation",
        [429, 200],
        {"tenantId": "<default>", "messageKey": "1", "processInstanceKey": "2"},
    )
    client = CamundaClient(
        configuration=_config(None),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    from camunda_orchestration_sdk.models.message_correlation_request import (
        MessageCorrelationRequest,
    )

    client.correlate_message(
        data=MessageCorrelationRequest(name="m", correlation_key="c")
    )
    assert script.hits == 2


def test_only_initiating_methods_are_marked_initiating() -> None:
    """Class guard: every generated method passing ``initiating=`` to the retry helper is
    an initiating call, and every initiating call (sync and async) passes it."""
    tree = ast.parse(_CLIENT_PY.read_text())
    marked: dict[str, set[str]] = {"CamundaClient": set(), "CamundaAsyncClient": set()}
    for cls in tree.body:
        if isinstance(cls, ast.ClassDef) and cls.name in marked:
            for fn in cls.body:
                if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                for n in ast.walk(fn):
                    if isinstance(n, ast.Call) and any(
                        k.arg == "initiating" for k in n.keywords
                    ):
                        marked[cls.name].add(fn.name)
    assert marked["CamundaClient"] == set(INITIATING_METHODS)
    assert marked["CamundaAsyncClient"] == set(INITIATING_METHODS)


class _ResourceExhaustedThenOk(_Script):
    def __call__(self, request: httpx.Request) -> httpx.Response:
        if not request.url.path.endswith(self.suffix):
            return httpx.Response(204)
        self.hits += 1
        if self.hits == 1:
            return httpx.Response(
                500,
                json={
                    "type": "about:blank",
                    "title": "RESOURCE_EXHAUSTED",
                    "status": 500,
                    "detail": "RESOURCE_EXHAUSTED",
                    "instance": "/",
                },
            )
        return httpx.Response(200, json=self.ok)


@pytest.mark.parametrize(
    ("method", "suffix", "ok", "kwargs"), _REPLAYABLE, ids=[o[0] for o in _REPLAYABLE]
)
def test_500_resource_exhausted_keeps_ordinary_retry_by_default(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
) -> None:
    # Only 429 / 503 fail fast; a 500 RESOURCE_EXHAUSTED keeps the previous retry.
    script = _ResourceExhaustedThenOk(suffix, [], ok)
    client = CamundaClient(
        configuration=_config(None),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    getattr(client, method)(**kwargs())
    assert script.hits == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "suffix", "ok", "kwargs"), _REPLAYABLE, ids=[o[0] for o in _REPLAYABLE]
)
async def test_500_resource_exhausted_keeps_ordinary_retry_by_default_async(
    method: str,
    suffix: str,
    ok: dict[str, Any],
    kwargs: Callable[[], dict[str, Any]],
) -> None:
    script = _ResourceExhaustedThenOk(suffix, [], ok)
    client = CamundaAsyncClient(
        configuration=_config(None),
        clock=ManualClock(),
        httpx_args={"transport": httpx.MockTransport(script)},
    )
    await getattr(client, method)(**kwargs())
    assert script.hits == 2
