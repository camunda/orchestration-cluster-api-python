"""Tests for hooks/post_gen/0465_version_added_defaults.py.

A required response field the spec dates after the oldest supported server must decode
with a default when that server omits it, with no hand-kept entry; fields older than the
floor and request-only schemas keep their checks.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from camunda_orchestration_sdk.errors import MissingRequiredFieldError

_root = Path(__file__).resolve().parents[2]
_hook_path = _root / "hooks" / "post_gen" / "0465_version_added_defaults.py"
_spec = importlib.util.spec_from_file_location("_version_added_hook", _hook_path)
assert _spec and _spec.loader
_hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hook)

_pre_path = _root / "hooks" / "pre_gen" / "0100_patch_bundled_spec.py"
_pre_spec = importlib.util.spec_from_file_location("_patch_bundled_spec", _pre_path)
assert _pre_spec and _pre_spec.loader
_pre = importlib.util.module_from_spec(_pre_spec)
_pre_spec.loader.exec_module(_pre)


def _added(*entries: tuple[str, str]) -> list[dict[str, str]]:
    return [{"propertyName": p, "addedInVersion": v} for p, v in entries]


def test_only_fields_added_after_the_floor_of_response_schemas_count() -> None:
    schemas = {
        "Base": {"x-properties-added-in-version": _added(("inherited", "8.11"))},
        "Result": {
            "allOf": [{"$ref": "#/components/schemas/Base"}],
            "x-properties-added-in-version": _added(
                ("old", "8.10"),
                ("alpha", "8.10.0-alpha3"),
                ("build", "8.10.0+build.7"),
                ("patch", "8.10.10"),
                ("new", "8.11"),
                ("pre", "8.12.0-alpha1"),
            ),
        },
    }
    added = _hook.version_added(schemas)["Result"]
    floor = _hook._version(_hook.OLDEST_SUPPORTED_SERVER)
    newer = sorted(p for p, v in added.items() if _hook._version(v) > floor)
    assert newer == ["inherited", "new", "patch", "pre"]


def test_response_schemas_leave_out_request_only_schemas() -> None:
    spec = {
        "paths": {
            "/x": {
                "post": {
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Req"}
                            }
                        }
                    },
                    "responses": {
                        "200": {
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/Res"}
                                }
                            }
                        }
                    },
                }
            }
        },
        "components": {
            "schemas": {
                "Req": {},
                "Res": {"properties": {"n": {"$ref": "#/components/schemas/Nested"}}},
                "Nested": {},
            }
        },
    }
    assert _hook.response_schemas(spec) == {"Res", "Nested"}


@pytest.mark.parametrize(
    ("prop", "expected"),
    [
        ({"type": "string", "nullable": True}, "None"),
        ({"allOf": [{"$ref": "#/components/schemas/Flag"}]}, "False"),
        ({"type": "integer", "default": 50}, "50"),
        ({"type": "integer"}, "0"),
        ({"type": "string"}, '""'),
        ({"$ref": "#/components/schemas/State"}, "'UNKNOWN'"),
        ({"type": "array", "items": {"type": "string"}}, "[]"),
        ({"type": "object", "additionalProperties": True}, "{}"),
        ({"$ref": "#/components/schemas/Nested"}, None),
        ({"type": "string", "enum": ["A", "B"]}, None),
    ],
)
def test_defaults_follow_the_field_schema(prop: dict, expected: str | None) -> None:
    schemas = {
        "Flag": {"type": "boolean"},
        "State": {"type": "string", "enum": ["ACTIVE", "UNKNOWN"]},
        "Nested": {"type": "object", "properties": {"a": {"type": "string"}}},
    }
    assert _hook.default_literal(schemas, prop) == expected


def test_configuration_from_a_server_predating_its_8_11_flags_decodes() -> None:
    from camunda_orchestration_sdk.models.authentication_configuration_response import (
        AuthenticationConfigurationResponse,
    )

    config = AuthenticationConfigurationResponse.from_dict(
        {"canLogout": True, "isLoginDelegated": False}
    )
    assert config.is_camunda_groups_enabled is False


def test_fields_older_than_the_floor_stay_required() -> None:
    from camunda_orchestration_sdk.models.authentication_configuration_response import (
        AuthenticationConfigurationResponse,
    )

    with pytest.raises(MissingRequiredFieldError):
        AuthenticationConfigurationResponse.from_dict({"isLoginDelegated": False})


def test_dates_survive_the_pre_gen_allof_flattening() -> None:
    """Hook 0465 reads the spec after pre-gen 0100 flattened ``allOf``; a child that
    dates its own fields must not lose its parent's dates."""
    _ref = "#/components/schemas/"
    spec = {
        "components": {
            "schemas": {
                "Parent": {
                    "type": "object",
                    "properties": {
                        "inherited": {"type": "boolean"},
                        "shared": {"type": "boolean"},
                    },
                    "x-properties-added-in-version": _added(
                        ("inherited", "8.11"), ("shared", "8.11")
                    ),
                },
                "Child": {
                    "allOf": [{"$ref": _ref + "Parent"}],
                    "type": "object",
                    "properties": {"own": {"type": "string"}},
                    "x-properties-added-in-version": _added(
                        ("own", "8.11"), ("shared", "8.12")
                    ),
                },
            }
        }
    }
    flat = _pre.SpecFlattener(spec).flatten_schema(spec)
    added = _hook.version_added(flat["components"]["schemas"])["Child"]
    # Both survive; the child's own date for a field wins over the parent's.
    assert added == {"own": "8.11", "shared": "8.12", "inherited": "8.11"}


@pytest.mark.parametrize(
    ("prop", "expected"),
    [
        (
            {"type": "array", "items": {"type": "string"}, "default": ["ACTIVE"]},
            "['ACTIVE']",
        ),
        (
            {
                "type": "object",
                "properties": {"a": {"type": "string"}},
                "default": {"a": "x"},
            },
            "{'a': 'x'}",
        ),
    ],
)
def test_list_and_object_defaults_from_the_spec_win(prop: dict, expected: str) -> None:
    assert _hook.default_literal({}, prop) == expected


@pytest.mark.parametrize("value", ["C:\\new", "line\nbreak", ["a\\b"]])
def test_defaults_are_patched_into_the_source_exactly(value: object) -> None:
    literal = _hook.default_literal({}, {"type": "string", "default": value})
    patched = _hook._load("0460_version_skew_defaults").apply(
        'x = d.pop("f")\n', "f", literal
    )
    namespace: dict[str, object] = {}
    exec(patched.replace("d.pop", "{}.get"), namespace)
    assert namespace["x"] == value
