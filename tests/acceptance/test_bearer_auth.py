"""CAMUNDA_AUTH_STRATEGY=BEARER: static bearer token auth (issue #555)."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from typing import ClassVar
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from camunda_orchestration_sdk.runtime.configuration_resolver import (
    CamundaSdkConfigPartial,
    ConfigurationResolver,
)

TOKEN = "nano-secret-token"


class _Recorder(BaseHTTPRequestHandler):
    seen: ClassVar[list[tuple[str, str | None]]] = []
    reject_all: ClassVar[bool] = False

    def _reply(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        type(self).seen.append((self.path, self.headers.get("Authorization")))
        if type(self).reject_all or self.path.endswith("/unauthorized"):
            data = b'{"title":"Unauthorized","status":401}'
            self.send_response(401)
            self.send_header("Content-Type", "application/problem+json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if self.path.endswith("/topology"):
            body = {
                "brokers": [],
                "clusterSize": 1,
                "partitionsCount": 1,
                "replicationFactor": 1,
                "gatewayVersion": "8.9.0",
                "lastCompletedChangeId": "-1",
                "clusterId": "c",
            }
        else:
            body = {"items": [], "page": {"totalItems": 0}}
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = _reply
    do_POST = _reply

    def log_message(self, format: str, *args: object) -> None:
        pass


@pytest.fixture
def server() -> Iterator[str]:
    _Recorder.seen = []
    _Recorder.reject_all = False
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Recorder)
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}/v2"
    finally:
        httpd.shutdown()
        httpd.server_close()


def _resolve(env: dict[str, str]):
    return ConfigurationResolver(environment=env).resolve().effective


def test_explicit_bearer_strategy() -> None:
    cfg = _resolve({"CAMUNDA_AUTH_STRATEGY": "BEARER", "CAMUNDA_BEARER_TOKEN": TOKEN})
    assert cfg.CAMUNDA_AUTH_STRATEGY == "BEARER"
    assert cfg.CAMUNDA_BEARER_TOKEN == TOKEN


def test_bearer_inferred_when_only_token_set() -> None:
    cfg = _resolve({"CAMUNDA_BEARER_TOKEN": TOKEN})
    assert cfg.CAMUNDA_AUTH_STRATEGY == "BEARER"


def test_oauth_and_basic_detection_take_precedence_over_bearer() -> None:
    cfg = _resolve(
        {"CAMUNDA_BEARER_TOKEN": TOKEN, "CAMUNDA_CLIENT_ID": "id", "CAMUNDA_CLIENT_SECRET": "s"}
    )
    assert cfg.CAMUNDA_AUTH_STRATEGY == "OAUTH"
    cfg = _resolve(
        {
            "CAMUNDA_BEARER_TOKEN": TOKEN,
            "CAMUNDA_BASIC_AUTH_USERNAME": "u",
            "CAMUNDA_BASIC_AUTH_PASSWORD": "p",
        }
    )
    assert cfg.CAMUNDA_AUTH_STRATEGY == "BASIC"


@pytest.mark.parametrize("token", [None, "", "   "])
def test_bearer_without_token_fails_at_construction(token: str | None) -> None:
    from camunda_orchestration_sdk import CamundaClient

    config: CamundaSdkConfigPartial = {"CAMUNDA_AUTH_STRATEGY": "BEARER"}
    if token is not None:
        config["CAMUNDA_BEARER_TOKEN"] = token
    with pytest.raises(Exception, match="CAMUNDA_BEARER_TOKEN is required"):
        CamundaClient(configuration=config)


def test_bearer_token_is_redacted_in_repr() -> None:
    cfg = _resolve({"CAMUNDA_BEARER_TOKEN": TOKEN})
    assert TOKEN not in repr(cfg)


def test_bearer_header_sent_on_rest_call_and_topology_probe_sync(server: str) -> None:
    from camunda_orchestration_sdk import CamundaClient

    with CamundaClient(
        configuration={"CAMUNDA_REST_ADDRESS": server, "CAMUNDA_BEARER_TOKEN": TOKEN}
    ) as client:
        client.get_topology()
        client.client.get_httpx_client().post("/process-instances/search", json={})

    paths = [p for p, _ in _Recorder.seen]
    assert any(p.endswith("/topology") for p in paths)
    assert any(p.endswith("/process-instances/search") for p in paths)
    assert all(auth == f"Bearer {TOKEN}" for _, auth in _Recorder.seen)


@pytest.mark.asyncio
async def test_bearer_header_sent_on_topology_probe_async(server: str) -> None:
    from camunda_orchestration_sdk import CamundaAsyncClient

    async with CamundaAsyncClient(
        configuration={
            "CAMUNDA_REST_ADDRESS": server,
            "CAMUNDA_AUTH_STRATEGY": "BEARER",
            "CAMUNDA_BEARER_TOKEN": TOKEN,
        }
    ) as client:
        await client.get_topology()

    assert _Recorder.seen
    assert all(auth == f"Bearer {TOKEN}" for _, auth in _Recorder.seen)


class _CapturingLogger:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def _log(self, msg: str, *args: object, **kwargs: object) -> None:
        self.lines.append(f"{msg} {args!r} {kwargs!r}")

    debug = info = warning = error = _log


def test_bearer_token_never_leaks_end_to_end(server: str) -> None:
    """The token must not appear in logs, client/provider renderings or raised errors."""
    from camunda_orchestration_sdk import CamundaClient

    logger = _CapturingLogger()
    renderings: list[str] = []
    with CamundaClient(
        configuration={
            "CAMUNDA_REST_ADDRESS": server,
            "CAMUNDA_BEARER_TOKEN": TOKEN,
            "CAMUNDA_SDK_LOG_LEVEL": "debug",
        },
        logger=logger,
    ) as client:
        client.get_topology()
        renderings += [repr(client), str(client), repr(client.auth_provider), str(client.auth_provider)]
        resp = client.client.get_httpx_client().get("/unauthorized")
        resp.read()
        assert resp.status_code == 401
        with pytest.raises(Exception) as excinfo:
            resp.raise_for_status()
        renderings += [str(excinfo.value), repr(excinfo.value)]

        # The SDK's own error path: a generated operation answered with 401.
        _Recorder.reject_all = True
        with pytest.raises(Exception) as sdk_exc:
            client.get_topology()
        err = sdk_exc.value
        renderings += [str(err), repr(err), repr(vars(err)) if hasattr(err, "__dict__") else ""]
        renderings += [str(a) for a in err.args]

    assert _Recorder.seen[-1][0].endswith("/topology")
    assert logger.lines, "debug logging produced no output; the log check would be vacuous"
    for text in [*logger.lines, *renderings]:
        assert TOKEN not in text
