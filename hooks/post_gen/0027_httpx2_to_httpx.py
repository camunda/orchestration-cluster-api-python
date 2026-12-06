"""Post-generation hook: keep the generated SDK on ``httpx``.

openapi-python-client 0.30 templates import ``httpx2`` (a renamed httpx fork) instead of
``httpx``. The published SDK depends on ``httpx`` and exposes ``httpx.Client`` /
``httpx.AsyncClient`` / ``httpx.Timeout`` in its public signatures, and the hand-written
runtime is built on ``httpx``. Switching packages would change the public surface and
add a dependency, so this hook rewrites every ``httpx2`` reference back to ``httpx``.
It runs before the other post-gen hooks, so they keep matching ``httpx`` anchors.
"""

from __future__ import annotations

import re
from pathlib import Path

_HTTPX2 = re.compile(r"\bhttpx2\b")


def to_httpx(source: str) -> str:
    """Rewrite all ``httpx2`` identifiers/imports in one module to ``httpx``."""
    return _HTTPX2.sub("httpx", source)


def run(context: dict[str, str]) -> None:
    package_dir = Path(context["out_dir"]) / "camunda_orchestration_sdk"
    changed = 0
    for path in sorted(package_dir.rglob("*.py")):
        original = path.read_text(encoding="utf-8")
        updated = to_httpx(original)
        if updated != original:
            path.write_text(updated, encoding="utf-8")
            changed += 1
    print(f"httpx2 -> httpx: rewrote {changed} module(s)")
    leftover = [
        str(p)
        for p in package_dir.rglob("*.py")
        if _HTTPX2.search(p.read_text(encoding="utf-8"))
    ]
    if leftover:
        raise RuntimeError(f"httpx2 references remain after rewrite: {leftover}")
