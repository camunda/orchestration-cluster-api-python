"""No publish path may upload a wheel that was not smoke-tested first (#389, #717).

9.0.2 was published although it could not be imported on Python 3.10. The gate only helps
while it runs before every upload, so this pins the step order of the release job.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"

_UPLOAD = re.compile(
    r"semantic-release publish|gh-action-pypi-publish|uv publish|twine upload|gh release upload"
)
_TAG = re.compile(r"semantic-release-with-retry\.sh|semantic-release version(?! --print)")
_SMOKE_CANDIDATE = re.compile(r"make smoke-wheel")
_SMOKE_DIST = re.compile(r"smoke-test-wheel\.sh dist/\*\.whl")
_BUILD_DIST = re.compile(r"^\s*uv build\s*$", re.MULTILINE)


def _jobs(workflow: str) -> dict[str, list[dict[str, Any]]]:
    data = cast(
        "dict[str, Any]", yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))
    )
    return {name: job.get("steps", []) for name, job in data["jobs"].items()}


def _matching(steps: list[dict[str, Any]], pattern: re.Pattern[str]) -> list[int]:
    return [
        i
        for i, step in enumerate(steps)
        if pattern.search(f"{step.get('run', '')}\n{step.get('uses', '')}")
    ]


def test_every_upload_follows_a_smoke_test_of_the_built_wheel() -> None:
    uploading = {n: s for n, s in _jobs("publish.yml").items() if _matching(s, _UPLOAD)}
    assert uploading, "no upload step found in publish.yml; update _UPLOAD"
    for name, steps in uploading.items():
        smoke = _matching(steps, _SMOKE_DIST)
        builds = _matching(steps, _BUILD_DIST)
        assert smoke and builds, f"job {name} uploads without smoke-testing dist/*.whl"
        assert max(builds) < min(smoke), f"job {name} rebuilds dist/ after the smoke test"
        assert max(smoke) < min(_matching(steps, _UPLOAD)), (
            f"job {name} uploads before the smoke test"
        )


def test_candidate_is_smoke_tested_before_anything_is_tagged() -> None:
    steps = _jobs("publish.yml")["release"]
    tagging = _matching(steps, _TAG)
    candidate = _matching(steps, _SMOKE_CANDIDATE)
    assert tagging and candidate
    assert max(candidate) < min(tagging)


def test_smoke_steps_cannot_be_skipped_or_ignored_when_uploading() -> None:
    steps = _jobs("publish.yml")["release"]
    upload_conditions = {steps[i].get("if") for i in _matching(steps, _UPLOAD)}
    for i in _matching(steps, _SMOKE_CANDIDATE) + _matching(steps, _SMOKE_DIST):
        assert {steps[i].get("if")} == upload_conditions
        assert not steps[i].get("continue-on-error")


def test_ci_smoke_tests_the_wheel() -> None:
    assert any(_matching(steps, _SMOKE_CANDIDATE) for steps in _jobs("ci.yml").values())
