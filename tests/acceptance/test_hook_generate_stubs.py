"""Tests for hooks/post_gen/1400_generate_stubs.py.

Regression guards for the .pyi stub generator. The stub generator must
preserve the *class* of declaration semantics from the source, not just the
happy path — e.g. a ``TypedDict`` declared with ``total=False`` must keep that
keyword in the stub, otherwise downstream type consumers (pyright-based API
changelog tooling) see every member as required.
"""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

# Import the numbered hook module via importlib (filename starts with a digit).
_hook_path = (
    Path(__file__).resolve().parents[2]
    / "hooks"
    / "post_gen"
    / "1400_generate_stubs.py"
)
_spec = importlib.util.spec_from_file_location("_generate_stubs", _hook_path)
assert _spec and _spec.loader
_hook = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hook)

_generate_stub = _hook._generate_stub


def _stub_for(tmp_path: Path, source: str) -> str:
    py_file = tmp_path / "sample.py"
    py_file.write_text(source, encoding="utf-8")
    stub = _generate_stub(py_file)
    assert stub is not None
    return stub


class TestClassKeywords:
    """Class-level keywords (e.g. TypedDict total=False) survive stubbing."""

    def test_typeddict_total_false_preserved(self, tmp_path: Path) -> None:
        stub = _stub_for(
            tmp_path,
            "from typing import TypedDict\n"
            "\n"
            "class Config(TypedDict, total=False):\n"
            "    SOME_KEY: str\n"
            "    OTHER_KEY: str | bool\n",
        )
        assert "class Config(TypedDict, total=False):" in stub
        assert "    SOME_KEY: str\n" in stub
        assert "    OTHER_KEY: str | bool\n" in stub

    def test_typeddict_without_keywords_unchanged(self, tmp_path: Path) -> None:
        stub = _stub_for(
            tmp_path,
            "from typing import TypedDict\n"
            "\n"
            "class Config(TypedDict):\n"
            "    SOME_KEY: str\n",
        )
        assert "class Config(TypedDict):" in stub

    def test_multiple_bases_and_keywords(self, tmp_path: Path) -> None:
        stub = _stub_for(
            tmp_path,
            "from typing import TypedDict\n"
            "\n"
            "class Base(TypedDict, total=False):\n"
            "    a: str\n"
            "\n"
            "class Child(Base, total=False):\n"
            "    b: str\n",
        )
        assert "class Base(TypedDict, total=False):" in stub
        assert "class Child(Base, total=False):" in stub

    def test_metaclass_keyword_preserved(self, tmp_path: Path) -> None:
        stub = _stub_for(
            tmp_path,
            "from abc import ABCMeta\n"
            "\n"
            "class Plugin(metaclass=ABCMeta):\n"
            "    name: str\n",
        )
        assert "class Plugin(metaclass=ABCMeta):" in stub


_ROOT = Path(__file__).resolve().parents[2]
_PACKAGE = "camunda_orchestration_sdk"


def _classes(root: Path, suffix: str) -> dict[tuple[str, str], ast.ClassDef]:
    """Top-level classes under ``root``, keyed by (module path, class name)."""
    return {
        (path.relative_to(root).with_suffix("").as_posix(), node.name): node
        for path in sorted(root.rglob(f"*{suffix}"))
        for node in ast.parse(path.read_text(encoding="utf-8")).body
        if isinstance(node, ast.ClassDef)
    }


def _assigned_public_attributes(node: ast.ClassDef) -> set[str]:
    return {
        sub.attr
        for sub in ast.walk(node)
        if isinstance(sub, ast.Attribute)
        and isinstance(sub.ctx, ast.Store)
        and isinstance(sub.value, ast.Name)
        and sub.value.id == "self"
        and not sub.attr.startswith("_")
    }


def _declared_attributes(node: ast.ClassDef) -> set[str]:
    """Annotated attributes and properties declared in the class body."""
    declared: set[str] = set()
    for sub in node.body:
        if isinstance(sub, ast.AnnAssign) and isinstance(sub.target, ast.Name):
            declared.add(sub.target.id)
        elif isinstance(sub, ast.FunctionDef) and any(
            isinstance(dec, ast.Name) and dec.id == "property"
            for dec in sub.decorator_list
        ):
            declared.add(sub.name)
    return declared


def test_stubs_declare_every_public_instance_attribute() -> None:
    """The hook copies class-body annotations, not ``self.x = ...`` assignments.

    A public attribute that is only assigned in a method is invisible to a tool that
    reads the stubs, so every one must be annotated in the class body (issue #726).
    """
    sources = _classes(_ROOT / "generated" / _PACKAGE, ".py")
    stubs = _classes(_ROOT / "stubs" / _PACKAGE, ".pyi")
    by_name: dict[str, list[ast.ClassDef]] = {}
    for (_, name), node in stubs.items():
        by_name.setdefault(name, []).append(node)

    def declared(node: ast.ClassDef) -> set[str]:
        result = _declared_attributes(node)
        for base in node.bases:
            # An ambiguous base name is not resolved: the check then fails loudly.
            candidates = by_name.get(base.id, []) if isinstance(base, ast.Name) else []
            if len(candidates) == 1:
                result |= declared(candidates[0])
        return result

    checked: set[str] = set()
    missing: list[str] = []
    for (module, name), node in sources.items():
        if name.startswith("_"):
            continue
        assigned = _assigned_public_attributes(node)
        if not assigned:
            continue
        checked.add(name)
        missing += [
            f"{module}:{name}.{attr}"
            for attr in sorted(assigned - declared(stubs[module, name]))
        ]

    # The scan must see the classes it exists for, or it passes on nothing.
    assert {"JobError", "JobWorker", "VariableTruncatedError", "ApiError"} <= checked
    assert missing == []
