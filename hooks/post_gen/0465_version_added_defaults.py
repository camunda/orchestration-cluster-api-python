"""Default response fields the spec dates after the oldest supported server.

The bundled spec records when each property was added
(``x-properties-added-in-version``). A required response field added after
``OLDEST_SUPPORTED_SERVER`` is missing from that server's responses, and the generated
``d.pop("field")`` (``pop_required`` after hook 1260) rejects the whole response. For
every such field of every schema a response reaches, this hook pops with a default taken
from the field's schema instead, with no hand-maintained list (as the Rust and Go SDKs
do):

- nullable: ``None`` (the spec's null for data that predates the field);
- the spec's own ``default``, when it has one;
- boolean ``False``, number ``0``, string ``""``, array ``[]``, map ``{}``;
- a string enum's ``UNSPECIFIED`` (else ``UNKNOWN``) value.

A field with no such default (a non-nullable nested object) fails generation: give it
an entry in hook 0460's ``VERSION_SKEW_DEFAULTS``. Fields listed there are left to it.
Fields added in ``OLDEST_SUPPORTED_SERVER`` or earlier stay required, as do request-only
schemas, which the SDK builds itself.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import yaml

# The oldest Camunda server this branch's SDK must decode responses from. A stable
# branch sets its own.
OLDEST_SUPPORTED_SERVER = "8.10"

EXTENSION = "x-properties-added-in-version"
_HERE = Path(__file__).resolve().parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, _HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise SystemExit(f"hook 0465: cannot load {name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _version(text: str) -> tuple[int, ...]:
    """The release ``(major, minor, patch)`` of ``text``. A prerelease or build suffix
    (``8.10.0-alpha3``, ``8.10.0+build.7``) is part of that release, not newer than it."""
    m = re.match(r"\s*v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?![\d.])", text)
    if not m:
        raise SystemExit(f"hook 0465: unreadable version {text!r} in {EXTENSION}")
    return tuple(int(g or 0) for g in m.groups())


def _ref_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def version_added(schemas: dict) -> dict[str, dict[str, str]]:
    """Schema name -> {wire name: added-in version}, including ``allOf`` parents."""

    def own(schema: dict) -> dict[str, str]:
        out = {}
        for entry in schema.get(EXTENSION) or []:
            if not isinstance(entry, dict) or not entry.get("propertyName"):
                raise SystemExit(f"hook 0465: malformed {EXTENSION} entry {entry!r}")
            out[entry["propertyName"]] = str(
                entry.get("addedInVersion") or entry.get("addedInVersionOverride") or ""
            )
        return out

    def collect(schema: dict, seen: frozenset) -> dict[str, str]:
        out: dict[str, str] = {}
        for sub in schema.get("allOf") or []:
            if isinstance(sub, dict) and sub.get("$ref"):
                name = _ref_name(sub["$ref"])
                if name not in seen and isinstance(schemas.get(name), dict):
                    out.update(collect(schemas[name], seen | {name}))
            elif isinstance(sub, dict):
                out.update(collect(sub, seen))
        out.update(own(schema))
        return out

    result = {}
    for name, schema in schemas.items():
        if isinstance(schema, dict):
            props = collect(schema, frozenset({name}))
            if props:
                result[name] = props
    return result


def response_schemas(spec: dict) -> set[str]:
    """Every component schema reachable from an operation's (or a shared) response."""
    schemas = spec.get("components", {}).get("schemas", {})
    seen: set[str] = set()
    stack: list = [spec.get("components", {}).get("responses") or {}]
    for item in (spec.get("paths") or {}).values():
        if isinstance(item, dict):
            stack.extend(
                op.get("responses") or {}
                for op in item.values()
                if isinstance(op, dict)
            )
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            ref = node.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/components/schemas/"):
                name = _ref_name(ref)
                if name not in seen:
                    seen.add(name)
                    stack.append(schemas.get(name))
            stack.extend(v for k, v in node.items() if k != "$ref")
        elif isinstance(node, list):
            stack.extend(node)
    return seen


def _property(
    schemas: dict, name: str, wire: str, seen: frozenset = frozenset()
) -> dict:
    schema = schemas.get(name)
    if not isinstance(schema, dict) or name in seen:
        return {}
    if wire in (schema.get("properties") or {}):
        return schema["properties"][wire]
    for sub in schema.get("allOf") or []:
        if isinstance(sub, dict) and sub.get("$ref"):
            found = _property(schemas, _ref_name(sub["$ref"]), wire, seen | {name})
        elif isinstance(sub, dict):
            found = (sub.get("properties") or {}).get(wire, {})
        else:
            found = {}
        if found:
            return found
    return {}


def _resolve(schemas: dict, prop: dict) -> dict:
    target, seen = prop, set()
    while True:
        if not target.get("$ref") and len(target.get("allOf") or []) == 1:
            target = target["allOf"][0]
            continue
        ref = target.get("$ref")
        if not isinstance(ref, str) or ref in seen:
            return target
        seen.add(ref)
        target = schemas.get(_ref_name(ref)) or {}


def default_literal(schemas: dict, prop: dict) -> str | None:
    """The Python literal an omitted field should decode from, or None if there is none."""
    resolved = _resolve(schemas, prop)
    if prop.get("nullable") or resolved.get("nullable"):
        return "None"
    default = prop.get("default", resolved.get("default"))
    # JSON values map onto Python literals; a JSON null default is no default.
    if isinstance(default, (bool, int, float, str, list, dict)):
        return repr(default)
    kind = resolved.get("type")
    if kind == "boolean":
        return "False"
    if kind in ("integer", "number"):
        return "0"
    if kind == "string":
        enum = resolved.get("enum")
        if not enum:
            return '""'
        for neutral in ("UNSPECIFIED", "UNKNOWN"):
            if neutral in enum:
                return repr(neutral)
        return None
    if kind == "array":
        return "[]"
    if kind == "object" and not resolved.get("properties"):
        return "{}"
    return None


def run(context: dict[str, str]) -> None:
    hook_0460 = _load("0460_version_skew_defaults")
    bundled = context.get("bundled_spec_path") or context.get("spec_path")
    if not bundled:
        raise SystemExit("hook 0465: no spec path in context")
    path = Path(bundled).resolve()
    schemas = hook_0460._load_schemas(path)
    with open(path, encoding="utf-8") as f:
        spec = json.load(f) if path.suffix == ".json" else yaml.safe_load(f)

    by_hand = {
        (schema, wire) for schema, _m, wire, _d, _r in hook_0460.VERSION_SKEW_DEFAULTS
    }
    models_dir = (
        Path(context["out_dir"]).resolve() / "camunda_orchestration_sdk" / "models"
    )
    modules = {}
    for f in models_dir.glob("*.py"):
        for m in re.finditer(
            r"^class (\w+)\b", f.read_text(encoding="utf-8"), re.MULTILINE
        ):
            modules[m.group(1)] = f

    limit = _version(OLDEST_SUPPORTED_SERVER)
    responses = response_schemas(spec)
    applied, missing = [], []
    for name, props in sorted(version_added(schemas).items()):
        if name not in responses:
            continue
        required = hook_0460._required(schemas, name)
        for wire, version in sorted(props.items()):
            if not version or _version(version) <= limit or wire not in required:
                continue
            if (name, wire) in by_hand:
                continue
            target = modules.get(name)
            if target is None:
                continue  # a schema the generator inlines (no model of its own)
            literal = default_literal(schemas, _property(schemas, name, wire))
            if literal is None:
                missing.append(f"{name}.{wire}")
                continue
            source = target.read_text(encoding="utf-8")
            if f'd.pop("{wire}", ' in source:
                continue
            target.write_text(hook_0460.apply(source, wire, literal), encoding="utf-8")
            applied.append(f"{name}.{wire}={literal}")
    if missing:
        raise SystemExit(
            f"hook 0465: no default for {missing}, which the spec dates after "
            f"{OLDEST_SUPPORTED_SERVER}; add them to VERSION_SKEW_DEFAULTS in hook 0460"
        )
    print(
        f"hook 0465: defaulted {len(applied)} response field(s) added after "
        f"{OLDEST_SUPPORTED_SERVER}: {applied}"
    )
