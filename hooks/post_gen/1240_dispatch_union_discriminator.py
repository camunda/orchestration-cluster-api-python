"""Post-generation hook: decode ``oneOf`` unions by their discriminator.

openapi-python-client ignores ``discriminator`` and decodes a union by trying each variant in
order. A variant that tolerates another variant's payload wins: every ``ClusterRestoreOperation``
decoded as ``ClusterRestoreBrokerOperation`` (its ``operation`` is a plain string; the fields of
the other variants landed in ``additional_properties``), and an ERROR probe result as
``UnsupportedProbeResult``, losing its ``message`` (issue #496).

For every discriminated union in the spec, this hook finds each generated ``_parse_*`` helper
that tries exactly that union's variants, and puts a dispatch on the discriminator in front of
the trial chain. Every mapping value is dispatched, including several values that map to one
variant. A value the spec does not know (a newer server) still falls through to the trial
chain, so it decodes as before.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

_MARKER = "discriminator = payload.get("


def _ref_name(node: object) -> str | None:
    ref = _mapping(node).get("$ref")
    if isinstance(ref, str) and "/" in ref:
        return ref.rsplit("/", 1)[-1]
    return None


def _load_spec(path: Path) -> object:
    text = path.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        import yaml  # available in the generation environment

        return yaml.safe_load(text)


Unions = dict[frozenset[str], tuple[str, str, list[tuple[str, str]]]]


def _mapping(node: object) -> dict[str, object]:
    """``node`` as a mapping with string keys, or empty when it is not one."""
    if not isinstance(node, dict):
        return {}
    return {key: value for key, value in node.items() if isinstance(key, str)}


def discriminated_unions(spec: object) -> Unions:
    """Map each union's variant class names to (union, property, [(value, class), ...]).

    Class names follow the generator's own rule (``title`` or schema name), so a schema with a
    title (``ProbeOkResult`` titled "OK probe result") resolves to ``OKProbeResult``. Values
    are the explicit mapping, then the schema name for a variant the mapping does not name.
    """
    from openapi_python_client.strings import ClassName

    schemas = _mapping(_mapping(_mapping(spec).get("components")).get("schemas"))

    def class_name(schema_name: str) -> str:
        title = _mapping(schemas.get(schema_name)).get("title")
        return str(
            ClassName(
                title if isinstance(title, str) and title else schema_name, "field_"
            )
        )

    unions: Unions = {}
    for name, node in schemas.items():
        schema = _mapping(node)
        discriminator = _mapping(schema.get("discriminator"))
        prop = discriminator.get("propertyName")
        one_of = schema.get("oneOf")
        if not isinstance(prop, str) or not isinstance(one_of, list):
            continue
        variants = [v for v in map(_ref_name, one_of) if v]
        if len(variants) != len(one_of) or len(set(variants)) < 2:
            continue
        values: list[tuple[str, str]] = []
        mapped: set[str] = set()
        for value, ref in _mapping(discriminator.get("mapping")).items():
            target = ref.rsplit("/", 1)[-1] if isinstance(ref, str) else None
            if target is not None and target in variants:
                values.append((value, class_name(target)))
                mapped.add(target)
        values.extend((v, class_name(v)) for v in variants if v not in mapped)
        key = frozenset(class_name(v) for v in variants)
        existing = unions.get(key)
        if existing and (existing[1], existing[2]) != (prop, values):
            raise RuntimeError(
                f"Unions {existing[0]} and {name} have the same variants but different "
                "discriminators; a generated parse helper cannot tell which one it decodes."
            )
        unions[key] = (name, prop, values)
    return unions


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


def _dispatch(indent: str, prop: str, values: list[tuple[str, str]]) -> list[str]:
    by_class: dict[str, list[str]] = {}
    for value, cls in values:
        by_class.setdefault(cls, []).append(value)
    lines = [
        f"{indent}if isinstance(data, dict):",
        f"{indent}    payload = cast(dict[str, Any], data)",
        f"{indent}    discriminator = payload.get({json.dumps(prop)})",
    ]
    for cls, cls_values in by_class.items():
        if len(cls_values) == 1:
            lines.append(
                f"{indent}    if discriminator == {json.dumps(cls_values[0])}:"
            )
        else:
            lines.append(f"{indent}    if discriminator in (")
            lines.extend(f"{indent}        {json.dumps(v)}," for v in cls_values)
            lines.append(f"{indent}    ):")
        lines.append(f"{indent}        return {cls}.from_dict(payload)")
    return [*lines, ""]


def rewrite(source: str, unions: Unions) -> tuple[str, list[str]]:
    """Insert the dispatch into every matching parse helper; return (source, unions hit)."""
    lines = source.split("\n")
    inserts: list[tuple[int, list[str], str]] = []
    for node in ast.walk(ast.parse(source)):
        if not (isinstance(node, ast.FunctionDef) and node.name.startswith("_parse")):
            continue
        match = unions.get(frozenset(_from_dict_classes(node)))
        if match is None:
            continue
        segment = "\n".join(lines[node.lineno - 1 : node.end_lineno])
        if _MARKER in segment:
            continue
        first = node.body[0]
        indent = " " * first.col_offset
        inserts.append(
            (first.lineno - 1, _dispatch(indent, match[1], match[2]), match[0])
        )
    for at, block, _ in sorted(inserts, key=lambda i: i[0], reverse=True):
        lines[at:at] = block
    return "\n".join(lines), [union for _, _, union in inserts]


def run(context: dict[str, str]) -> None:
    bundled = context.get("bundled_spec_path")
    if not bundled or not Path(bundled).exists():
        print("dispatch-union-discriminator: no bundled spec, skipping")
        return
    unions = discriminated_unions(_load_spec(Path(bundled)))
    package = Path(context["out_dir"]) / "camunda_orchestration_sdk"

    hits: dict[str, int] = {}
    for path in sorted(package.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        if ".from_dict(" not in source:
            continue
        new_source, hit = rewrite(source, unions)
        if new_source != source:
            if "from typing import" not in new_source or "cast" not in new_source:
                raise RuntimeError(f"{path}: dispatch needs typing.cast/Any imported")
            path.write_text(new_source, encoding="utf-8")
        for union in hit:
            hits[union] = hits.get(union, 0) + 1

    summary = ", ".join(f"{name} x{count}" for name, count in sorted(hits.items()))
    print(
        f"dispatch-union-discriminator: {summary or 'no discriminated unions decoded'}"
    )
