"""Translate ECMAScript Unicode property escapes to Python ``re`` syntax.

The upstream spec uses ``\\p{L}`` (letters) and ``\\p{N}`` (numbers), which
Python's ``re`` does not support. Shared by the pre-gen spec rewrite and the
post-gen semantic-type / composite-alias emitters so they cannot drift.

Translation:

- ``\\p{L}`` -> a class of every code point in Unicode general category L*
- ``\\p{N}`` -> a class of every code point in Unicode general category N*

Both classes are computed from ``unicodedata`` and emitted as ASCII
``\\uXXXX`` / ``\\UXXXXXXXX`` ranges. Built-in shorthands are not exact:
``[^\\W\\d_]`` still admits non-decimal numerics (``²``, ``½``, ``Ⅳ``) and
``\\d`` misses them.

A character class mixing escapes with literals, e.g. ``[\\p{L}\\p{N}_\\-]``,
becomes a non-capturing alternation ``(?:[<L>]|[<N>]|[_\\-])``.

Mapping ``\\p{L}`` to bare ``\\w`` (the old approach) admitted digits and ``_``
wherever the spec allows letters only, and put ranges such as ``0-9`` next to
``\\w`` in one class (CodeQL ``py/overly-large-range``).
"""

from __future__ import annotations

import re
import sys
import unicodedata


# The generated classes depend on the generator interpreter's Unicode database.
# Pin it so regenerating on another Python cannot silently change generated
# output. Bump together with .python-version (see CONTRIBUTING.md).
PINNED_UNICODE_VERSION = "16.0.0"

# Checked when a translation is first needed (generation time), not on import:
# the acceptance suite imports the hooks on every supported Python (3.10+).


def unicode_version_matches_pin() -> bool:
    return unicodedata.unidata_version == PINNED_UNICODE_VERSION


def _check_unicode_version() -> None:
    if not unicode_version_matches_pin():
        raise RuntimeError(
            f"Unicode database {unicodedata.unidata_version} != pinned "
            f"{PINNED_UNICODE_VERSION}: run the generator with the Python in "
            ".python-version (uv run), or bump PINNED_UNICODE_VERSION deliberately."
        )


def _esc(cp: int) -> str:
    return f"\\u{cp:04x}" if cp <= 0xFFFF else f"\\U{cp:08x}"


def _category_class(prefix: str) -> str:
    """A ``[...]`` class matching exactly the code points in category ``prefix``*."""
    parts: list[str] = []
    start = -1
    for cp in range(sys.maxunicode + 2):
        inside = (
            cp <= sys.maxunicode and unicodedata.category(chr(cp)).startswith(prefix)
        )
        if inside and start < 0:
            start = cp
        elif not inside and start >= 0:
            end = cp - 1
            parts.append(_esc(start) if start == end else f"{_esc(start)}-{_esc(end)}")
            start = -1
    return "[" + "".join(parts) + "]"


_PROPERTY_MAP: dict[str, str] = {}


def _property_map() -> dict[str, str]:
    """Escape -> class map, built (and the Unicode pin checked) on first use."""
    if not _PROPERTY_MAP:
        _check_unicode_version()
        _PROPERTY_MAP[r"\p{L}"] = _category_class("L")
        _PROPERTY_MAP[r"\p{N}"] = _category_class("N")
    return _PROPERTY_MAP

# A character class (optionally negated) and its body, honouring backslash escapes.
_CHAR_CLASS_RE = re.compile(r"\[(\^?)((?:\\.|[^\]\\])*)\]")


def _convert_class(match: re.Match[str]) -> str:
    negated, body = match.group(1), match.group(2)
    if "\\p{" not in body:
        return match.group(0)
    if negated:
        # An alternation cannot express a complement; splice the range bodies
        # into the existing negated class so [^\p{L}] keeps its semantics.
        for esc, replacement in _property_map().items():
            body = body.replace(esc, replacement[1:-1])
        return f"[^{body}]"
    alternatives: list[str] = []
    for esc, replacement in _property_map().items():
        if esc in body:
            alternatives.append(replacement)
            body = body.replace(esc, "")
    if body:
        # A leftover leading caret was a literal; keep it from negating the class.
        if body.startswith("^"):
            body = "\\" + body
        alternatives.append(f"[{body}]")
    return "(?:" + "|".join(alternatives) + ")"


def convert_unicode_regex(pattern: str) -> str:
    """Convert Unicode property escapes in ``pattern`` to Python ``re`` syntax."""
    if "\\p{" not in pattern:
        return pattern
    result = _CHAR_CLASS_RE.sub(_convert_class, pattern)
    for esc, replacement in _property_map().items():
        result = result.replace(esc, replacement)
    return result
