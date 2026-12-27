"""Guard that no wheel can be tagged or uploaded without passing the smoke test (#389, #716)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"
SMOKE = "scripts/smoke-test-wheel.sh"


def _jobs(workflow: str) -> dict[str, Any]:
    return yaml.safe_load((WORKFLOWS / workflow).read_text(encoding="utf-8"))["jobs"]


def _release_steps() -> list[dict[str, Any]]:
    return _jobs("publish.yml")["release"]["steps"]


def _indexes(steps: list[dict[str, Any]], *needles: str) -> list[int]:
    return [
        i
        for i, step in enumerate(steps)
        if any(n in f"{step.get('run', '')} {step.get('uses', '')}" for n in needles)
    ]


def test_candidate_is_smoke_tested_before_anything_is_tagged():
    steps = _release_steps()
    [tag] = _indexes(steps, "semantic-release version --no-commit")
    assert any(i < tag for i in _indexes(steps, SMOKE))


def test_built_files_are_smoke_tested_between_the_build_and_every_upload():
    steps = _release_steps()
    uploads = _indexes(steps, "semantic-release publish", "gh-action-pypi-publish")
    assert len(uploads) == 2, "expected the GitHub release and PyPI uploads"
    exact_file_checks = _indexes(steps, f"{SMOKE} dist/*.whl")
    assert exact_file_checks, "the files in dist/ are never smoke-tested"
    last_build = max(
        i
        for i in _indexes(steps, "uv build", "semantic-release version --no-commit")
        if i < min(uploads)
    )
    assert any(last_build < i < min(uploads) for i in exact_file_checks)


def test_smoke_steps_run_whenever_a_release_does_and_block_it():
    steps = _release_steps()
    [tag] = _indexes(steps, "semantic-release version --no-commit")
    checks = _indexes(steps, SMOKE)
    assert checks
    for i in checks:
        assert steps[i].get("if") == steps[tag].get("if")
        assert not steps[i].get("continue-on-error")


def test_ci_smoke_tests_the_wheel_before_merge():
    job = _jobs("ci.yml").get("smoke-wheel")
    assert job, "ci.yml has no smoke-wheel job"
    assert "if" not in job
    assert _indexes(job["steps"], "make smoke-wheel")
