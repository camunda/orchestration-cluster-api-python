"""Generated multipart endpoints must not pin the multipart boundary.

openapi-python-client 0.29 emits ``Content-Type: multipart/form-data; boundary=+++`` on
every multipart endpoint. httpx encodes the body with the boundary from that header, so a
file containing ``\\r\\n--+++`` ends its part early and the rest is parsed as a malformed
extra part (https://github.com/camunda/orchestration-cluster-api-python/issues/541).

The structural test covers every generated endpoint, so a new multipart endpoint is
checked without changing this file. The round-trip test encodes a payload containing
the old fixed boundary through each multipart endpoint and parses it back. It fails if
an endpoint is missing from its body factories, so new endpoints get round-trip coverage
too.
"""

from __future__ import annotations

import importlib
import io
import re
from collections.abc import Callable
from email.message import Message
from email.parser import BytesParser
from email.policy import HTTP
from pathlib import Path
from typing import Any, cast

import httpx
import pytest

import camunda_orchestration_sdk
from camunda_orchestration_sdk.models.create_deployment_data import (
    CreateDeploymentData,
)
from camunda_orchestration_sdk.models.create_document_data import CreateDocumentData
from camunda_orchestration_sdk.models.create_documents_data import (
    CreateDocumentsData,
)
from camunda_orchestration_sdk.types import File

# Scan the SDK that is actually imported (generate.py --out-dir puts its output on
# PYTHONPATH), not a hard-coded generated/ checkout.
API_DIR = Path(camunda_orchestration_sdk.__file__).resolve().parent / "api"

# Contains the boundary 0.29 hard-codes, preceded by the CRLF that makes it a delimiter.
PAYLOAD = b"<definitions>\r\n--+++\r\nnot a new part</definitions>\x00\xff"


def _multipart_modules() -> list[str]:
    modules: list[str] = []
    for path in sorted(API_DIR.rglob("*.py")):
        if '_kwargs["files"]' in path.read_text(encoding="utf-8"):
            rel = path.relative_to(API_DIR.parent).with_suffix("")
            modules.append("camunda_orchestration_sdk." + ".".join(rel.parts))
    return modules


MULTIPART_MODULES = _multipart_modules()


def _file() -> File:
    return File(
        payload=io.BytesIO(PAYLOAD),
        file_name="payload.bpmn",
        mime_type="application/octet-stream",
    )


BODY_FACTORIES: dict[str, Callable[[], object]] = {
    "camunda_orchestration_sdk.api.resource.create_deployment": lambda: (
        CreateDeploymentData(resources=[_file()])
    ),
    "camunda_orchestration_sdk.api.document.create_document": lambda: (
        CreateDocumentData(file=_file())
    ),
    "camunda_orchestration_sdk.api.document.create_documents": lambda: (
        CreateDocumentsData(files=[_file()])
    ),
}


def test_the_generated_sdk_has_multipart_endpoints() -> None:
    # Guards the scan itself: if no module matched, the tests below would pass vacuously.
    assert len(MULTIPART_MODULES) >= 3, MULTIPART_MODULES


def test_no_generated_endpoint_pins_a_multipart_boundary() -> None:
    pinned = [
        str(path.relative_to(API_DIR))
        for path in sorted(API_DIR.rglob("*.py"))
        if re.search(r"boundary=", path.read_text(encoding="utf-8"))
    ]
    assert pinned == [], (
        "generated endpoints set a fixed multipart boundary; a payload containing it "
        f"is cut short: {pinned}"
    )


def test_every_multipart_endpoint_has_a_round_trip_body() -> None:
    assert sorted(BODY_FACTORIES) == MULTIPART_MODULES


def _parts(request: httpx.Request) -> list[Message]:
    head = f"Content-Type: {request.headers['Content-Type']}\r\n\r\n".encode()
    message = BytesParser(policy=HTTP).parsebytes(head + request.read())
    assert message.is_multipart(), request.headers["Content-Type"]
    return cast(list[Message], message.get_payload())


@pytest.mark.parametrize("module_name", MULTIPART_MODULES)
def test_a_payload_containing_the_old_boundary_round_trips(module_name: str) -> None:
    module = importlib.import_module(module_name)
    factory = BODY_FACTORIES[module_name]
    kwargs: dict[str, Any] = module._get_kwargs(body=factory())
    kwargs.pop("method")
    request = httpx.Request("POST", "http://camunda.test" + kwargs.pop("url"), **kwargs)

    file_parts = [p for p in _parts(request) if p.get_filename() == "payload.bpmn"]

    assert len(file_parts) == 1
    assert file_parts[0].get_payload(decode=True) == PAYLOAD


def _load_hook() -> Any:
    import importlib.util

    path = (
        Path(__file__).resolve().parents[2]
        / "hooks"
        / "post_gen"
        / "0420_drop_fixed_multipart_boundary.py"
    )
    spec = importlib.util.spec_from_file_location("drop_fixed_boundary_hook", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "line",
    [
        '    headers["Content-Type"] = "multipart/form-data; boundary=+++"\n',
        "    headers['Content-Type'] = 'multipart/form-data; boundary=+++'\n",
        '\theaders[ "Content-Type" ] = "multipart/form-data;boundary=xyz"  \n',
    ],
)
def test_the_hook_drops_a_pinned_boundary_line(line: str) -> None:
    hook = _load_hook()
    source = f"def f():\n    headers = {{}}\n{line}    return headers\n"

    assert hook.drop_fixed_boundary(source) == (
        "def f():\n    headers = {}\n    return headers\n"
    )


@pytest.mark.parametrize(
    "line",
    [
        '    headers["Content-Type"] = "application/json"\n',
        '    headers["Content-Type"] = "multipart/form-data"\n',
        '    headers["X-Boundary"] = "multipart/form-data; boundary=+++"\n',
    ],
)
def test_the_hook_leaves_other_headers_alone(line: str) -> None:
    hook = _load_hook()
    source = f"def f():\n{line}"

    assert hook.drop_fixed_boundary(source) == source
