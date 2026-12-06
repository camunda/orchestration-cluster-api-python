"""The generated SDK must use ``httpx``, never openapi-python-client 0.30's ``httpx2``."""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PKG = ROOT / "generated" / "camunda_orchestration_sdk"


def _load_hook():
    spec = importlib.util.spec_from_file_location(
        "httpx2_hook", ROOT / "hooks" / "post_gen" / "0027_httpx2_to_httpx.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_hook_rewrites_imports_and_annotations() -> None:
    src = "import httpx2\n\nx: httpx2.AsyncClient | None = None\nmyhttpx2y = 1\n"
    out = _load_hook().to_httpx(src)
    assert "import httpx\n" in out
    assert "httpx.AsyncClient" in out
    assert "myhttpx2y" in out


def test_generated_package_has_no_httpx2() -> None:
    offenders = [
        str(p.relative_to(PKG))
        for p in PKG.rglob("*.py")
        if re.search(r"\bhttpx2\b", p.read_text(encoding="utf-8"))
    ]
    assert offenders == []
