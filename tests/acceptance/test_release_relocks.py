"""The release commit must carry every file that records the project's version.

python-semantic-release bumps the files in ``version_toml`` and commits them. ``uv.lock``
also records the project's own version, so a release that leaves it out lands a stale
lock. The next ``uv sync`` then rewrites it, which the backport workflow rejects as a
change outside its generated paths (#521).

This drives the configured ``build_command`` the way a release does: bump every
``version_toml`` target in a scratch git repository, run the command (minus the
``uv build`` step, which needs the generated package), and check that ``uv.lock`` now
records the new version and is staged for the release commit.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import cast

import pytest
from packaging.version import Version

if sys.version_info >= (3, 11):
    import tomllib
else:  # Python 3.10 has no tomllib; tomli is its backport.
    tomllib = pytest.importorskip("tomli")

REPO_ROOT = Path(__file__).resolve().parents[2]
PROJECT_FILES = ("pyproject.toml", "uv.lock", "README.md")


def _release_config() -> dict[str, object]:
    with (REPO_ROOT / "pyproject.toml").open("rb") as fh:
        return tomllib.load(fh)["tool"]["semantic_release"]


def _locked_project_version(lock: Path, name: str) -> Version:
    with lock.open("rb") as fh:
        packages = tomllib.load(fh)["package"]
    (entry,) = [p for p in packages if p["name"] == name]
    return Version(entry["version"])


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout


@pytest.mark.skipif(shutil.which("uv") is None, reason="needs uv on PATH")
def test_release_build_command_relocks_and_stages_uv_lock(tmp_path: Path) -> None:
    config = _release_config()
    for name in PROJECT_FILES:
        shutil.copy2(REPO_ROOT / name, tmp_path / name)
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".")
    _git(
        tmp_path,
        "-c",
        "user.name=t",
        "-c",
        "user.email=t@example.com",
        "commit",
        "-qm",
        "base",
    )

    with (tmp_path / "pyproject.toml").open("rb") as fh:
        project = tomllib.load(fh)["project"]
    old = project["version"]
    new = f"{Version(old).major + 1}.0.0"

    # Bump what python-semantic-release bumps: every version_toml target.
    version_toml = config["version_toml"]
    assert isinstance(version_toml, list)
    targets = cast("list[object]", version_toml)
    for target in targets:
        assert isinstance(target, str)
        file_name, key = target.split(":", 1)
        assert key == "project.version", f"unexpected version_toml target {target}"
        path = tmp_path / file_name
        text = path.read_text(encoding="utf-8")
        needle = f'version = "{old}"'
        assert text.count(needle) == 1, f"cannot find {needle} in {file_name}"
        path.write_text(text.replace(needle, f'version = "{new}"'), encoding="utf-8")

    build_command = config["build_command"]
    assert isinstance(build_command, str)
    steps = [
        line.strip()
        for line in build_command.splitlines()
        if line.strip()
        and not line.strip().startswith("uv build")
        and line.strip() != "set -e"
    ]
    env = {
        **os.environ,
        "NEW_VERSION": new,
        "PACKAGE_NAME": project["name"],
    }
    env.pop("VIRTUAL_ENV", None)
    for step in steps:
        subprocess.run(step, shell=True, cwd=tmp_path, env=env, check=True)

    assert _locked_project_version(tmp_path / "uv.lock", project["name"]) == Version(
        new
    ), "build_command must relock so uv.lock records the released version"
    staged = _git(tmp_path, "diff", "--cached", "--name-only").split()
    assert "uv.lock" in staged, (
        "build_command must stage uv.lock so it lands in the release commit"
    )


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash on PATH")
def test_release_build_command_aborts_when_any_step_fails(tmp_path: Path) -> None:
    """A failing relock or staging step must fail the whole build command.

    Otherwise the release proceeds and commits a stale ``uv.lock``. Each non-final
    step is replaced in turn by ``false``; the remaining steps are stubbed out.
    """
    build_command = _release_config()["build_command"]
    assert isinstance(build_command, str)
    lines = [line.strip() for line in build_command.splitlines() if line.strip()]
    steps = [i for i, line in enumerate(lines) if line != "set -e"]
    for failing in steps[:-1]:
        script = "\n".join(
            "false" if i == failing else (line if line == "set -e" else ":")
            for i, line in enumerate(lines)
        )
        result = subprocess.run(["bash", "-c", script], cwd=tmp_path)
        assert result.returncode != 0, (
            f"build_command must abort when {lines[failing]!r} fails"
        )
