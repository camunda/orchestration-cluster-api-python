"""Let httpx choose the multipart boundary for each request.

openapi-python-client 0.29 makes every multipart endpoint send
``Content-Type: multipart/form-data; boundary=+++``. httpx encodes the body with the
boundary from that header, so an uploaded file containing ``\\r\\n--+++`` ends its part
early and the rest is parsed as a malformed extra part
(https://github.com/camunda/orchestration-cluster-api-python/issues/541).

This hook removes that header line. httpx then sets ``Content-Type`` itself, with a
random boundary for each request. openapi-python-client 0.30 makes the same change
upstream (openapi-generators/openapi-python-client#1511). Once the generator stops
emitting the line, this hook finds nothing to change and does nothing.
"""

from __future__ import annotations

import re
from pathlib import Path

FIXED_BOUNDARY_LINE = re.compile(
    r"""^[ \t]*headers\[\s*["']Content-Type["']\s*\]\s*=\s*"""
    r"""["']multipart/form-data;\s*boundary=[^"'\n]*["'][ \t]*\n""",
    re.MULTILINE,
)


def drop_fixed_boundary(source: str) -> str:
    """Return ``source`` without lines that pin a multipart boundary."""

    return FIXED_BOUNDARY_LINE.sub("", source)


def run(context: dict[str, str]) -> None:
    api_dir = Path(context["out_dir"]) / "camunda_orchestration_sdk" / "api"
    if not api_dir.exists():
        print(f"API directory not found at {api_dir}")
        return

    changed: list[str] = []
    for path in sorted(api_dir.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        fixed = drop_fixed_boundary(source)
        if fixed != source:
            path.write_text(fixed, encoding="utf-8")
            changed.append(str(path.relative_to(api_dir)))

    print(
        f"Dropped the fixed multipart boundary from {len(changed)} endpoint(s): {changed}"
    )
