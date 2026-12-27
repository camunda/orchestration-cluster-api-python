"""Polymorphic values are decoded by the spec discriminator, not by trial (issue #496).

openapi-python-client ignores ``discriminator`` and decodes a ``oneOf`` union by trying each
variant in order. A variant that accepts the payload of another wins: every
``ClusterRestoreOperation`` decoded as ``ClusterRestoreBrokerOperation`` (its ``operation`` is a
plain string, and the extra fields of the other variants land in ``additional_properties``), and
an ERROR probe result decoded as ``UnsupportedProbeResult``. Post-gen hook 1240 dispatches on the
discriminator. One discriminator value can map to a schema that other values map to as well
(``ClusterRestoreOperation`` maps three operations to ``ClusterRestoreBrokerOperation``), so every
value is checked, not one per variant.

The class guard runs every generated parse site of every discriminated union in the bundled spec
against every discriminator value. The end-to-end tests drive two of them through a real response
parser.
"""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

import httpx
import pytest
import yaml

from camunda_orchestration_sdk import models
from camunda_orchestration_sdk.api.recovery import restore, restore_as_cluster_admin
from camunda_orchestration_sdk.client import Client

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_DIR = REPO_ROOT / "generated" / "camunda_orchestration_sdk"
BUNDLED_SPEC = REPO_ROOT / "generated" / "bundled_spec.yaml"


def _spec() -> dict[str, Any]:
    return cast(
        dict[str, Any], yaml.safe_load(BUNDLED_SPEC.read_text(encoding="utf-8"))
    )


def _refs(node: object) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        for key, value in cast(dict[str, Any], node).items():
            if key == "$ref" and isinstance(value, str):
                found.add(value.rsplit("/", 1)[-1])
            else:
                found |= _refs(value)
    elif isinstance(node, list):
        for item in cast(list[Any], node):
            found |= _refs(item)
    return found


def _decoded_schemas(spec: dict[str, Any]) -> set[str]:
    """Schemas the SDK decodes: referenced from a model or from a response."""
    schemas = spec["components"]["schemas"]
    used = {
        ref for name, schema in schemas.items() for ref in _refs(schema) if ref != name
    }
    for path_item in spec["paths"].values():
        for operation in path_item.values():
            if isinstance(operation, dict):
                used |= _refs(cast(dict[str, Any], operation).get("responses", {}))
    return used


def _ref_name(node: object) -> str | None:
    if isinstance(node, dict):
        ref = cast(dict[str, Any], node).get("$ref")
        if isinstance(ref, str):
            return ref.rsplit("/", 1)[-1]
    return None


def _discriminator_values(union: dict[str, Any]) -> dict[str, str]:
    """Discriminator value -> variant schema, explicit mapping first, then implicit names."""
    discriminator = union["discriminator"]
    values = {
        value: ref.rsplit("/", 1)[-1]
        for value, ref in discriminator.get("mapping", {}).items()
    }
    for variant in union["oneOf"]:
        name = _ref_name(variant)
        if name and name not in values.values():
            values[name] = name
    return values


def _sample(schema: dict[str, Any], schemas: dict[str, Any], depth: int = 0) -> Any:
    """A minimal instance of ``schema``: its required properties, with valid values."""
    assert depth < 20, "schema recursion"
    name = _ref_name(schema)
    if name:
        return _sample(schemas[name], schemas, depth + 1)
    if "allOf" in schema:
        parts = [_sample(part, schemas, depth + 1) for part in schema["allOf"]]
        if not all(isinstance(part, dict) for part in parts):
            return parts[0]
        merged: dict[str, Any] = {}
        for part in parts:
            merged.update(part)
        rest = {key: value for key, value in schema.items() if key != "allOf"}
        if rest.get("properties"):
            merged.update(_sample(rest, schemas, depth + 1))
        return merged
    for key in ("oneOf", "anyOf"):
        if key in schema:
            return _sample(schema[key][0], schemas, depth + 1)
    if "enum" in schema:
        return next(v for v in schema["enum"] if v is not None)
    kind = schema.get("type")
    if kind == "object" or "properties" in schema:
        props = schema.get("properties", {})
        return {
            key: _sample(props[key], schemas, depth + 1)
            for key in schema.get("required", [])
        }
    if kind == "array":
        if schema.get("minItems", 0) > 0:
            return [_sample(schema["items"], schemas, depth + 1)]
        return []
    if "example" in schema:
        return schema["example"]
    if kind == "string":
        formatted = {"date-time": "2025-01-01T00:00:00.000Z", "date": "2025-01-01"}
        if schema.get("format") in formatted:
            return formatted[schema["format"]]
        pattern = schema.get("pattern")
        candidates = ["x", "1", "a1", "x-1"]
        return next(c for c in candidates if not pattern or re.search(pattern, c))
    if kind in ("integer", "number"):
        return schema.get("minimum", 1)
    if kind == "boolean":
        return True
    return {}


def _variant_payload(
    value: str, variant: str, union: dict[str, Any], schemas: dict[str, Any]
):
    payload = _sample(schemas[variant], schemas)
    payload[union["discriminator"]["propertyName"]] = value
    return payload


def _from_dict_classes(func: ast.FunctionDef) -> list[str]:
    """Classes whose ``from_dict`` ``func`` calls itself, not through a nested helper."""
    classes: list[str] = []
    pending: list[ast.AST] = list(func.body)
    while pending:
        node = pending.pop()
        if isinstance(node, ast.FunctionDef):
            continue
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "from_dict"
            and isinstance(node.func.value, ast.Name)
        ):
            classes.append(node.func.value.id)
        pending.extend(ast.iter_child_nodes(node))
    return classes


def _parse_sites() -> list[tuple[str, frozenset[str], Callable[[object], object]]]:
    """Every nested ``_parse_*`` helper in the package that decodes a union of models.

    The helpers are local functions, so each one is compiled on its own, with its module's
    globals and the model classes its enclosing ``from_dict`` imports locally.
    """
    sites: list[tuple[str, frozenset[str], Callable[[object], object]]] = []
    namespace_models = {k: v for k, v in vars(models).items() if isinstance(v, type)}
    for path in sorted(PACKAGE_DIR.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        module_name = ".".join(
            path.relative_to(PACKAGE_DIR.parent).with_suffix("").parts
        )
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.FunctionDef) and node.name.startswith("_parse")
            ):
                continue
            classes = _from_dict_classes(node)
            if len(set(classes)) < 2:
                continue
            module = __import__(module_name, fromlist=["_"])
            namespace: dict[str, Any] = {**vars(module), **namespace_models}
            code = compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec")
            exec(code, namespace)
            sites.append(
                (
                    f"{path.relative_to(PACKAGE_DIR)}:{node.lineno}",
                    frozenset(classes),
                    namespace[node.name],
                )
            )
    return sites


def _cases() -> list[Any]:
    # Class names come from the generator's own naming rule, so the guard follows a renamed
    # schema or title without edits. The generator is installed only on Python >= 3.11.
    try:
        from openapi_python_client import strings
    except ImportError:
        reason = "generator not installed (Python < 3.11)"
        return [
            pytest.param(None, None, None, None, marks=pytest.mark.skip(reason=reason))
        ]

    def class_name(schema_name: str, schemas: dict[str, Any]) -> str:
        return str(
            strings.ClassName(
                schemas[schema_name].get("title") or schema_name, "field_"
            )
        )

    spec = _spec()
    schemas: dict[str, Any] = spec["components"]["schemas"]
    decoded = _decoded_schemas(spec)
    sites = _parse_sites()
    cases: list[Any] = []
    for union_name, union in schemas.items():
        if "discriminator" not in union or "oneOf" not in union:
            continue
        variants = {class_name(v, schemas) for v in map(_ref_name, union["oneOf"]) if v}
        union_sites = [site for site in sites if site[1] == variants]
        if len(variants) < 2:
            continue  # nothing to choose between
        # A union inlined into a property is no longer referenced by name, but its parse
        # site is still found by its variants. Only a referenced union must have one: an
        # unreferenced one may be a request body, which the SDK never decodes.
        assert union_sites or union_name not in decoded, (
            f"no generated parse site decodes {union_name} ({sorted(variants)})"
        )
        for value, variant in _discriminator_values(union).items():
            payload = _variant_payload(value, variant, union, schemas)
            expected = class_name(variant, schemas)
            for location, _classes, parse in union_sites:
                cases.append(
                    pytest.param(
                        parse,
                        payload,
                        expected,
                        union["discriminator"]["propertyName"],
                        id=f"{union_name}={value}@{location}",
                    )
                )
    return cases


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if (
        metafunc.function.__name__
        == "test_every_discriminator_value_decodes_as_its_variant"
    ):
        metafunc.parametrize(("parse", "payload", "expected", "prop"), _cases())


def test_every_discriminator_value_decodes_as_its_variant(
    parse: Callable[[object], object], payload: dict[str, Any], expected: str, prop: str
) -> None:
    decoded = parse(dict(payload))
    assert type(decoded).__name__ == expected
    assert cast(Any, decoded).to_dict()[prop] == payload[prop]


# --- end to end ----------------------------------------------------------------------------------


def _restore_cases() -> list[Any]:
    schemas = json.loads(
        (REPO_ROOT / "external-spec" / "bundled" / "rest-api.bundle.json").read_text(
            "utf-8"
        )
    )["components"]["schemas"]
    union = schemas["ClusterRestoreOperation"]
    return [
        pytest.param(
            value, variant, _variant_payload(value, variant, union, schemas), id=value
        )
        for value, variant in _discriminator_values(union).items()
    ]


@pytest.mark.parametrize(
    "module", [restore, restore_as_cluster_admin], ids=lambda m: m.__name__
)
@pytest.mark.parametrize(("value", "variant", "operation"), _restore_cases())
def test_restore_response_keeps_every_operation_variant(
    module: Any, value: str, variant: str, operation: dict[str, Any]
) -> None:
    body = {
        "changeId": "7",
        "plannedChanges": [{"physicalTenantId": None, "operations": [operation]}],
    }
    parsed = module._parse_response(
        client=Client(base_url="http://localhost"),
        response=httpx.Response(202, json=body),
    )
    assert isinstance(parsed, models.ClusterRestoreResponse)
    decoded = parsed.planned_changes[0].operations[0]
    # These variants have no title, so the class is named after the schema.
    assert type(decoded).__name__ == variant
    assert parsed.to_dict()["plannedChanges"][0]["operations"][0] == operation


def test_restore_operation_with_an_unknown_value_still_decodes() -> None:
    planned = models.ClusterRestorePlannedChange.from_dict(
        {
            "physicalTenantId": None,
            "operations": [{"operation": "SomeFutureOperation", "brokerId": "1"}],
        }
    )
    assert planned.to_dict()["operations"][0]["operation"] == "SomeFutureOperation"


def test_error_probe_result_is_not_read_as_unsupported() -> None:
    # Imported here: a stable line without the probe API skips this test only.
    create_probe = pytest.importorskip(
        "camunda_orchestration_sdk.api.probe.create_probe"
    )
    payload = {"outcome": "ERROR", "worker": "w", "message": "boom"}
    parsed = create_probe._parse_response(
        client=Client(base_url="http://localhost"),
        response=httpx.Response(200, json=payload),
    )
    assert type(parsed).__name__ == "ErrorProbeResult"
    assert parsed.message == "boom"
