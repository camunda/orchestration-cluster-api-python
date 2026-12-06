"""Translate ECMAScript Unicode property escapes to Python ``re`` syntax.

The upstream spec uses ``\\p{L}`` (letters) and ``\\p{N}`` (numbers), which
Python's ``re`` does not support. Shared by the pre-gen spec rewrite and the
post-gen semantic-type / composite-alias emitters so they cannot drift.

Translation:

- ``\\p{L}`` -> ``[^\\W\\d_]`` (word characters minus digits and ``_``: letters)
- ``\\p{N}`` -> ``\\d`` (Unicode decimal digits)

A character class mixing escapes with literals, e.g. ``[\\p{L}\\p{N}_\\-]``,
becomes a non-capturing alternation ``(?:[^\\W\\d_]|\\d|[_\\-])``.

Mapping ``\\p{L}`` to bare ``\\w`` (the old approach) admitted digits and ``_``
wherever the spec allows letters only, and put ranges such as ``0-9`` next to
``\\w`` in one class (CodeQL ``py/overly-large-range``).
"""

from __future__ import annotations

import re

UNICODE_PROPERTY_MAP: dict[str, str] = {
    r"\p{L}": r"[^\W\d_]",
    r"\p{N}": r"\d",
}

# A non-negated character class body, honouring backslash escapes.
_CHAR_CLASS_RE = re.compile(r"\[(?!\^)((?:\\.|[^\]\\])*)\]")


def _convert_class(match: re.Match[str]) -> str:
    body = match.group(1)
    if "\\p{" not in body:
        return match.group(0)
    alternatives: list[str] = []
    for esc, replacement in UNICODE_PROPERTY_MAP.items():
        if esc in body:
            alternatives.append(replacement)
            body = body.replace(esc, "")
    if body:
        alternatives.append(f"[{body}]")
    return "(?:" + "|".join(alternatives) + ")"


def convert_unicode_regex(pattern: str) -> str:
    """Convert Unicode property escapes in ``pattern`` to Python ``re`` syntax."""
    result = _CHAR_CLASS_RE.sub(_convert_class, pattern)
    for esc, replacement in UNICODE_PROPERTY_MAP.items():
        result = result.replace(esc, replacement)
    return result
