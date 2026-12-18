"""The committed uv.lock must record the committed project version.

``uv.lock`` also records the project's own version. If it disagrees with
``pyproject.toml``, the next ``uv sync`` rewrites it, which the backport workflow
rejects as a change outside its generated paths (#521).

Releases are tag-only (camunda/sdk-infra#157): python-semantic-release stamps the version
into ``pyproject.toml`` in the release workspace and commits nothing, so neither file is
bumped by a release. A version changed by hand (for example the next-major stamp in
RELEASE.md) must be relocked with ``uv lock`` in the same change.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from packaging.version import Version

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10 has no tomllib; tomli is its backport.
    tomllib = pytest.importorskip("tomli")

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_uv_lock_records_the_project_version() -> None:
    with (REPO_ROOT / "pyproject.toml").open("rb") as fh:
        project = tomllib.load(fh)["project"]
    with (REPO_ROOT / "uv.lock").open("rb") as fh:
        packages = tomllib.load(fh)["package"]
    (entry,) = [p for p in packages if p["name"] == project["name"]]
    assert Version(entry["version"]) == Version(project["version"]), (
        "uv.lock records a different project version than pyproject.toml; run `uv lock`"
    )


def test_release_commits_nothing() -> None:
    # A release that commits again would need the relock back in build_command (#521).
    with (REPO_ROOT / "pyproject.toml").open("rb") as fh:
        config = tomllib.load(fh)["tool"]["semantic_release"]
    assert "git add" not in config.get("build_command", "")
    workflow = (REPO_ROOT / ".github/workflows/publish.yml").read_text(encoding="utf-8")
    assert "semantic-release version --no-commit" in workflow
