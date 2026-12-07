"""Convert Unicode property escapes in regex patterns to Python-compatible syntax.

The upstream OpenAPI spec may use ECMAScript-style Unicode property escapes
such as ``\\p{L}`` (Unicode letter) and ``\\p{N}`` (Unicode digit).  Python's
built-in ``re`` module does not support these.  This hook rewrites them to
equivalents that work with ``re`` (see ``hooks/post_gen/_unicode_regex.py``).

Runs early in the pre-gen pipeline so all downstream hooks and the generator
see Python-compatible patterns.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import yaml

# The translation lives in hooks/post_gen/_unicode_regex.py, shared with the
# post-gen emitters so the two cannot drift. Load it by path: the post_gen
# directory is not on sys.path while pre-gen hooks run.
_SHARED = Path(__file__).resolve().parent.parent / "post_gen" / "_unicode_regex.py"
_spec = importlib.util.spec_from_file_location("_unicode_regex", _SHARED)
assert _spec is not None and _spec.loader is not None
_unicode_regex = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_unicode_regex)


def _convert_pattern(pattern: str) -> str:
    """Replace Unicode property escapes in a regex pattern string."""
    result: str = _unicode_regex.convert_unicode_regex(pattern)
    return result


def _walk_and_convert(node: Any, converted: list[str]) -> None:
    """Recursively walk a parsed spec and convert any 'pattern' values."""
    if isinstance(node, dict):
        if "pattern" in node and isinstance(node["pattern"], str):
            original = node["pattern"]
            updated = _convert_pattern(original)
            if updated != original:
                node["pattern"] = updated
                # Keep the spec's pattern for readable validation errors
                # (post-gen 0700 reads it when no bundler metadata exists).
                node.setdefault("x-original-pattern", original)
                converted.append(f"  {original!r} -> {updated!r}")
        for value in node.values():  # type: ignore[reportUnknownVariableType]
            _walk_and_convert(value, converted)
    elif isinstance(node, list):
        for item in node:  # type: ignore[reportUnknownVariableType]
            _walk_and_convert(item, converted)


def run(context: dict[str, str]) -> None:
    spec_path = Path(context["bundled_spec_path"])
    if not spec_path.exists():
        print(f"Spec file not found at {spec_path}")
        return

    with open(spec_path, "r") as f:
        spec: dict[str, Any] = yaml.safe_load(f)

    converted: list[str] = []
    _walk_and_convert(spec, converted)

    if converted:
        with open(spec_path, "w") as f:
            yaml.safe_dump(spec, f, sort_keys=False, allow_unicode=True)
        print(
            f"Converted {len(converted)} Unicode regex patterns to Python-compatible syntax:"
        )
        for line in converted:
            print(line)
    else:
        print("No Unicode regex patterns found to convert.")
