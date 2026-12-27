"""Tests for ``VariableSearchQueryResult.to_variable_dict()`` (issue #33).

The results come from ``search_variables`` on the real clients over a mock transport.
"""

from __future__ import annotations

import ast
import asyncio
import importlib.util
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from camunda_orchestration_sdk import (
    CamundaAsyncClient,
    CamundaClient,
    VariableSearchQueryResult,
)
from camunda_orchestration_sdk.runtime import (
    VariableDeserializationError,
    VariableScopeCollisionError,
    VariableTruncatedError,
)

_ROOT = Path(__file__).resolve().parents[2]
_CONFIG: Any = {
    "CAMUNDA_REST_ADDRESS": "http://localhost:8080/v2",
    "CAMUNDA_AUTH_STRATEGY": "NONE",
}


def _item(
    name: str, value: str, *, scope_key: str = "100", truncated: bool = False
) -> dict[str, Any]:
    return {
        "value": value,
        "isTruncated": truncated,
        "name": name,
        "tenantId": "<default>",
        "variableKey": "1",
        "scopeKey": scope_key,
        "processInstanceKey": "100",
        "rootProcessInstanceKey": None,
    }


def _body(*items: dict[str, Any], total: int | None = None) -> dict[str, Any]:
    return {
        "items": list(items),
        "page": {
            "totalItems": len(items) if total is None else total,
            "hasMoreTotalItems": False,
            "startCursor": None,
            "endCursor": None,
        },
    }


@pytest.fixture(params=["sync", "async"])
def search(request: pytest.FixtureRequest) -> Any:
    """Run ``search_variables`` on one of the clients against a canned response."""

    def run(body: dict[str, Any]) -> VariableSearchQueryResult:
        transport = httpx.MockTransport(lambda _request: httpx.Response(200, json=body))
        args: Any = {"transport": transport}
        if request.param == "sync":
            with CamundaClient(configuration=_CONFIG, httpx_args=args) as client:
                return client.search_variables()

        async def run_async() -> VariableSearchQueryResult:
            async with CamundaAsyncClient(
                configuration=_CONFIG, httpx_args=args
            ) as client:
                return await client.search_variables()

        return asyncio.run(run_async())

    return run


def test_decodes_every_json_type(search: Any) -> None:
    expected = {
        "text": "a",
        "integer": 1,
        "decimal": 1.5,
        "flag": True,
        "nothing": None,
        "list": [1, "b"],
        "object": {"nested": {"x": 1}},
    }
    result = search(_body(*(_item(k, json.dumps(v)) for k, v in expected.items())))

    assert result.to_variable_dict() == expected


def test_empty_result_is_an_empty_dict(search: Any) -> None:
    assert search(_body()).to_variable_dict() == {}


def test_existing_surface_is_unchanged(search: Any) -> None:
    body = _body(_item("a", '"x"'), _item("b", "tru", truncated=True))
    result = search(body)

    assert [i.value for i in result.items] == ['"x"', "tru"]
    assert result.page.total_items == 2
    assert result.to_dict() == body


def test_same_name_in_several_scopes_raises(search: Any) -> None:
    result = search(
        _body(_item("a", "1", scope_key="200"), _item("a", "1", scope_key="100"))
    )

    with pytest.raises(VariableScopeCollisionError, match="scope_key") as exc:
        result.to_variable_dict()

    assert exc.value.name == "a"
    assert exc.value.scope_keys == ["100", "200"]


@pytest.mark.parametrize("value", ['{"a": "b', "12345"])
def test_truncated_value_raises_even_if_it_parses(search: Any, value: str) -> None:
    result = search(_body(_item("ok", "1"), _item("big", value, truncated=True)))

    with pytest.raises(VariableTruncatedError, match="truncate_values=False") as exc:
        result.to_variable_dict()

    assert exc.value.name == "big"
    assert "'big'" in str(exc.value)


def test_invalid_json_raises(search: Any) -> None:
    result = search(_body(_item("bad", "not-json")))

    with pytest.raises(VariableDeserializationError) as exc:
        result.to_variable_dict()

    assert exc.value.name == "bad"


def test_covers_only_the_returned_page(search: Any) -> None:
    result = search(_body(_item("a", "1"), total=50))

    assert result.to_variable_dict() == {"a": 1}
    assert "only the page" in (VariableSearchQueryResult.to_variable_dict.__doc__ or "")


def test_stub_declares_the_method() -> None:
    stub = (
        _ROOT
        / "stubs/camunda_orchestration_sdk/models/variable_search_query_result.pyi"
    ).read_text(encoding="utf-8")
    assert "def to_variable_dict(self) -> dict[str, Any]: ..." in stub


def _classes(path: Path) -> dict[str, ast.ClassDef]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}


def test_stub_declares_every_public_instance_attribute() -> None:
    """The stub hook copies class-body annotations, not ``self.x = ...`` assignments."""
    module = "camunda_orchestration_sdk/runtime/typed_variables"
    stubs = _classes(_ROOT / f"stubs/{module}.pyi")
    assigned: set[str] = set()
    declared: set[str] = set()
    for name, node in _classes(_ROOT / "runtime/typed_variables.py").items():
        assigned |= {
            f"{name}.{sub.attr}"
            for sub in ast.walk(node)
            if isinstance(sub, ast.Attribute)
            and isinstance(sub.ctx, ast.Store)
            and isinstance(sub.value, ast.Name)
            and sub.value.id == "self"
            and not sub.attr.startswith("_")
        }
        declared |= {
            f"{name}.{sub.target.id}"
            for sub in stubs[name].body
            if isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name)
        }

    assert "VariableTruncatedError.name" in assigned
    assert assigned - declared == set()


def _load_hook() -> Any:
    path = _ROOT / "hooks/post_gen/1360_variable_search_result_dict.py"
    spec = importlib.util.spec_from_file_location("_variable_dict_hook", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_hook_is_idempotent_and_rejects_an_unknown_shape() -> None:
    hook = _load_hook()
    once = hook.apply("class R:\n    @classmethod\n    def from_dict(cls): ...\n")
    assert once.count("def to_variable_dict(") == 1
    assert hook.apply(once) == once
    with pytest.raises(SystemExit, match="found 0"):
        hook.apply("class R: ...\n")
