"""Regression guard for regex patterns emitted into ``semantic_types.py``.

The spec uses ECMAScript Unicode property escapes (``\\p{L}``, ``\\p{N}``),
which Python ``re`` lacks. Translating ``\\p{L}`` to ``\\w`` over-admits digits
and ``_`` wherever the spec allows letters only (e.g. a ProcessDefinitionId
starting with a digit), and produces overlapping class ranges flagged by
CodeQL ``py/overly-large-range``.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

_ROOT = Path(__file__).resolve().parents[2]
_HOOKS = _ROOT / "hooks" / "post_gen"
sys.path.insert(0, str(_HOOKS))
_spec = importlib.util.spec_from_file_location(
    "_gen_semantic_types", _HOOKS / "0700_generate_semantic_types.py"
)
assert _spec and _spec.loader
_hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hook)

_unicode_regex = sys.modules.get("_unicode_regex") or __import__("_unicode_regex")

# The translated classes depend on the generator interpreter's Unicode
# database; the generated SDK tests below run on every supported Python.
needs_pinned_unicode = pytest.mark.skipif(
    not _unicode_regex.unicode_version_matches_pin(),
    reason="translation tests need the generator's pinned Unicode database",
)

_BUNDLE = _ROOT / "external-spec" / "bundled" / "rest-api.bundle.json"

# Boundary characters: (char, is \p{L}, is \p{N})
_CHARS: list[tuple[str, bool, bool]] = [
    ("a", True, False),
    ("Z", True, False),
    ("é", True, False),
    ("ж", True, False),
    ("0", False, True),
    ("9", False, True),
    ("٣", False, True),  # Arabic-Indic digit three
    ("²", False, True),  # superscript two (No): \w-based shorthands misclassify
    ("½", False, True),  # vulgar fraction one half (No)
    ("Ⅳ", False, True),  # Roman numeral four (Nl)
    ("ʰ", True, False),  # modifier letter (Lm)
    ("ǅ", True, False),  # titlecase letter (Lt)
    ("_", False, False),
    ("-", False, False),
    (".", False, False),
    (" ", False, False),
    ("$", False, False),
]


def _spec_patterns() -> list[str]:
    found: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            p = node.get("pattern")
            if isinstance(p, str) and "\\p{" in p:
                found.add(p)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(json.loads(_BUNDLE.read_text()))
    return sorted(found)


def _ecma_class_matches(body: str, ch: str, letter: bool, number: bool) -> bool:
    """Reference semantics for a non-negated class using only \\p{L}/\\p{N}
    plus literal chars/escapes."""
    if "\\p{L}" in body and letter:
        return True
    if "\\p{N}" in body and number:
        return True
    rest = body.replace("\\p{L}", "").replace("\\p{N}", "")
    return bool(rest) and re.fullmatch(f"[{rest}]", ch) is not None


def test_spec_has_unicode_property_patterns() -> None:
    assert _spec_patterns(), "expected \\p{..} patterns in the bundled spec"


@needs_pinned_unicode
@pytest.mark.parametrize("pattern", _spec_patterns())
def test_converted_classes_match_ecmascript_semantics(pattern: str) -> None:
    converted = _hook._convert_unicode_regex(pattern)
    assert "\\p{" not in converted
    # Check each original character class in isolation.
    for body in re.findall(r"\[([^\]^][^\]]*)\]", pattern):
        if "\\p{" not in body:
            continue
        py = _hook._convert_unicode_regex(f"[{body}]")
        for ch, letter, number in _CHARS:
            expected = _ecma_class_matches(body, ch, letter, number)
            actual = re.fullmatch(py, ch) is not None
            assert actual == expected, (
                f"class [{body}] -> {py!r}: char {ch!r} expected {expected}"
            )


@needs_pinned_unicode
def test_converted_patterns_have_no_range_overlapping_word_class() -> None:
    """CodeQL py/overly-large-range: no class may combine \\w with a range."""
    for pattern in _spec_patterns():
        converted = _hook._convert_unicode_regex(pattern)
        for body in re.findall(r"\[((?:\\.|[^\]\\])*)\]", converted):
            if "\\w" in body:
                assert not re.search(r"(?<!\\)\w-\w", body), (pattern, converted)


@pytest.mark.parametrize(
    "hook",
    [
        "pre_gen/0075_convert_unicode_regex.py",
        "post_gen/0700_generate_semantic_types.py",
        "post_gen/0800_generate_composite_alias_models.py",
    ],
)
def test_every_hook_uses_the_shared_translation(hook: str) -> None:
    """All \\p{..} translations go through one helper so they cannot drift."""
    src = (_ROOT / "hooks" / hook).read_text()
    assert "_unicode_regex" in src
    assert '"\\w"' not in src and "r\"\\w\"" not in src


def test_generated_semantic_types_reject_leading_digit() -> None:
    from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId

    with pytest.raises(ValueError):
        ProcessDefinitionId("1process")
    assert ProcessDefinitionId("process_1-v.2") == "process_1-v.2"


@needs_pinned_unicode
def test_process_id_rejects_leading_digit() -> None:
    pat = _hook._convert_unicode_regex("^[\\p{L}_][\\p{L}\\p{N}_\\-\\.]*$")
    assert re.fullmatch(pat, "1process") is None
    assert re.fullmatch(pat, "-process") is None
    assert re.fullmatch(pat, "_process-1.v2") is not None
    assert re.fullmatch(pat, "prozess_ä٣") is not None


@pytest.mark.parametrize("ch", ["²", "½", "Ⅳ", "٣", "0"])
def test_process_id_rejects_leading_non_letter_numerics(ch: str) -> None:
    from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId

    with pytest.raises(ValueError):
        ProcessDefinitionId(f"{ch}process")
    assert ProcessDefinitionId(f"p{ch}") == f"p{ch}"


@needs_pinned_unicode
def test_property_classes_match_unicode_categories_exactly() -> None:
    """Every code point: translated \\p{L}/\\p{N} agree with unicodedata."""
    import sys
    import unicodedata

    letter = re.compile(_hook._convert_unicode_regex("[\\p{L}]"))
    number = re.compile(_hook._convert_unicode_regex("[\\p{N}]"))
    for cp in range(sys.maxunicode + 1):
        ch = chr(cp)
        cat = unicodedata.category(ch)
        assert (letter.fullmatch(ch) is not None) == cat.startswith("L"), hex(cp)
        assert (number.fullmatch(ch) is not None) == cat.startswith("N"), hex(cp)


def test_generated_pattern_errors_report_spec_pattern() -> None:
    """Every emitted ``pat = ...`` (used only in error messages) is the spec's
    original pattern, never the KB-sized expanded \\p{..} class."""
    src = (
        _ROOT / "generated" / "camunda_orchestration_sdk" / "semantic_types.py"
    ).read_text(encoding="utf-8")
    pats = re.findall(r"^\s*pat = (.*)$", src, re.MULTILINE)
    assert pats
    for p in pats:
        assert len(p) < 200, p[:120]
        assert "\\\\u" not in p and "\\\\U" not in p


def test_process_id_error_message_is_readable() -> None:
    from camunda_orchestration_sdk.semantic_types import ProcessDefinitionId

    with pytest.raises(ValueError) as e:
        ProcessDefinitionId("1process")
    assert "\\p{L}" in str(e.value)
    assert len(str(e.value)) < 300


def test_translation_refuses_unpinned_unicode_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(_unicode_regex, "PINNED_UNICODE_VERSION", "0.0.0")
    monkeypatch.setattr(_unicode_regex, "_PROPERTY_MAP", {})
    with pytest.raises(RuntimeError, match="pinned"):
        _unicode_regex.convert_unicode_regex("[\\p{L}]")


def test_spec_fallback_reports_original_pattern() -> None:
    schemas = {
        "Id": {
            "type": "string",
            "pattern": "^[a]$",
            "x-original-pattern": "^[\\p{L}]$",
        }
    }
    direct = _hook._extract_constraints(schemas["Id"], schemas)
    via_ref = _hook._extract_constraints({"$ref": "#/components/schemas/Id"}, schemas)
    via_all_of = _hook._extract_constraints(
        {"allOf": [{"$ref": "#/components/schemas/Id"}]}, schemas
    )
    for c in (direct, via_ref, via_all_of):
        assert c["specPattern"] == "^[\\p{L}]$"
        assert c["pattern"] == "^[a]$"


def test_unicode_database_is_pinned() -> None:
    import unicodedata

    generator_python = (_ROOT / ".python-version").read_text().strip()
    if "%d.%d" % sys.version_info[:2] != generator_python:
        pytest.skip("pin applies to the generator interpreter (.python-version)")

    pinned = re.search(
        r'PINNED_UNICODE_VERSION = "([^"]+)"',
        (_HOOKS / "_unicode_regex.py").read_text(encoding="utf-8"),
    )
    assert pinned
    assert unicodedata.unidata_version == pinned.group(1)


@needs_pinned_unicode
@pytest.mark.parametrize(
    "pattern, matches, rejects",
    [
        (r"^[^\p{L}]$", ["1", "!", "_"], ["a", "é", "Ж"]),
        (r"^[^\p{N}]$", ["a", "!"], ["1", "²", "Ⅳ"]),
        (r"^[^\p{L}\p{N}_]$", ["!", "-"], ["a", "1", "_", "²"]),
    ],
)
def test_negated_unicode_classes_keep_complement(
    pattern: str, matches: list[str], rejects: list[str]
) -> None:
    rx = re.compile(_unicode_regex.convert_unicode_regex(pattern))
    for s in matches:
        assert rx.fullmatch(s), (pattern, s)
    for s in rejects:
        assert not rx.fullmatch(s), (pattern, s)


@needs_pinned_unicode
@pytest.mark.parametrize(
    "pattern, matches, rejects",
    [
        # Literal caret left at the head of the remainder must stay literal.
        (r"^[\p{L}^]$", ["a", "^"], ["1", "!"]),
        (r"^[\p{N}^_]$", ["1", "^", "_"], ["a", "!"]),
        # Escaped brackets inside the class are literals, not class delimiters.
        (r"^[\p{L}\[\]]$", ["a", "[", "]"], ["1", "!"]),
        (r"^[^\p{L}\]]$", ["1", "!"], ["a", "]"]),
    ],
)
def test_unicode_classes_keep_literal_metacharacters(
    pattern: str, matches: list[str], rejects: list[str]
) -> None:
    rx = re.compile(_unicode_regex.convert_unicode_regex(pattern))
    for s in matches:
        assert rx.fullmatch(s), (pattern, s)
    for s in rejects:
        assert not rx.fullmatch(s), (pattern, s)


@needs_pinned_unicode
@pytest.mark.parametrize(
    ("pattern", "matches", "rejects"),
    [
        (r"^\[\p{L}+\]$", ["[ab]"], ["ab", "[1]"]),
        (r"^\[[\p{L}]\]$", ["[a]"], ["a", "[1]"]),
        (r"^[\p{L}\]]+$", ["a]"], ["1"]),
        (r"^\\p{L}$", ["\\p{L}"], ["a"]),
        (r"^[\\p{L}]+$", ["\\p{L}"], ["a1"]),
        (r"^\p{N}\[$", ["1["], ["a["]),
    ],
)
def test_escaped_brackets_and_backslashes_stay_literal(
    pattern: str, matches: list[str], rejects: list[str]
) -> None:
    compiled = re.compile(_hook._convert_unicode_regex(pattern))
    for s in matches:
        assert compiled.fullmatch(s), (pattern, s)
    for s in rejects:
        assert not compiled.fullmatch(s), (pattern, s)
