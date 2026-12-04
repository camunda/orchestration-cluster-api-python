"""Guard: SDK code must not pin TLS key-exchange groups, curves, ciphers or versions.

Pinning any of these would silently disable the post-quantum hybrid key
exchange (X25519MLKEM768) that OpenSSL 3.5+ negotiates by default.
See README "Post-quantum TLS".
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _generated_package_dir() -> Path:
    """Locate the SDK package under test (honours generate.py --out-dir via PYTHONPATH)."""
    spec = importlib.util.find_spec("camunda_orchestration_sdk")
    if spec is not None and spec.submodule_search_locations:
        return Path(next(iter(spec.submodule_search_locations))).resolve()
    return ROOT / "generated" / "camunda_orchestration_sdk"


SCANNED_DIRS = [ROOT / "runtime", ROOT / "hooks", _generated_package_dir()]


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)

PINNING_PATTERNS = [
    re.compile(r"\.set_ciphers\s*\("),
    re.compile(r"\.set_ecdh_curve\s*\("),
    re.compile(r"\.set_groups\s*\("),
    re.compile(r"\.minimum_version\s*(?::[^=\n]*)?=(?!=)"),
    re.compile(r"\.maximum_version\s*(?::[^=\n]*)?=(?!=)"),
    re.compile(r"\bOP_NO_TLSv1_3\b"),
    re.compile(r"\bPROTOCOL_TLSv1(_[12])?\b"),
    re.compile(r"\bciphers\s*=\s*[\"']"),
]


def find_pinning(source: str) -> list[str]:
    return [p.pattern for p in PINNING_PATTERNS if p.search(source)]


@pytest.mark.parametrize(
    "snippet",
    [
        "ctx.set_ciphers('ECDHE+AESGCM')",
        "ctx.set_ecdh_curve('prime256v1')",
        "ctx.minimum_version = ssl.TLSVersion.TLSv1_2",
        "ctx.maximum_version = ssl.TLSVersion.TLSv1_2",
        "ctx.minimum_version: ssl.TLSVersion = ssl.TLSVersion.TLSv1_2",
        "ctx.maximum_version: ssl.TLSVersion = ssl.TLSVersion.TLSv1_2",
        "ctx.options |= ssl.OP_NO_TLSv1_3",
        "httpx.create_ssl_context(ciphers='ECDHE')",
    ],
)
def test_detector_flags_pinning(snippet: str) -> None:
    assert find_pinning(snippet)


@pytest.mark.parametrize(
    "snippet",
    [
        "if ctx.minimum_version == ssl.TLSVersion.TLSv1_2: pass",
        "assert ctx.maximum_version == ssl.TLSVersion.MAXIMUM_SUPPORTED",
        "x: bool = ctx.maximum_version == ssl.TLSVersion.TLSv1_3",
    ],
)
def test_detector_ignores_read_only_comparisons(snippet: str) -> None:
    assert not find_pinning(snippet)


@pytest.mark.parametrize("base", SCANNED_DIRS, ids=_display)
def test_scanned_dirs_exist_and_contain_python(base: Path) -> None:
    d = _display(base)
    assert base.is_dir(), f"scanned dir {d} missing; guard would pass vacuously"
    assert any(base.rglob("*.py")), f"no .py files under {d}"


def test_sdk_code_does_not_pin_tls_parameters() -> None:
    offenders: list[str] = []
    for base in SCANNED_DIRS:
        assert base.is_dir(), f"scanned dir {_display(base)} missing; guard would pass vacuously"
        for path in base.rglob("*.py"):
            hits = find_pinning(path.read_text(encoding="utf-8"))
            if hits:
                offenders.append(f"{_display(path)}: {hits}")
    assert not offenders, (
        "SDK code pins TLS groups/ciphers/versions, which can disable "
        "post-quantum key exchange:\n" + "\n".join(offenders)
    )
