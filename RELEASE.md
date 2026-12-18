# Release Process

This document describes the branching strategy, release streams, and publishing process for the Camunda Orchestration SDK for Python.

## Overview

The SDK follows a multi-stream release model:

| Branch | PyPI Index | Purpose |
|--------|------------|---------|
| `main` | `--pre` (dev) | Development stream, dev pre-releases |
| `stable/<major>` (current) | Default | Stable releases |
| `stable/<major>` (older) | Default | Maintenance releases |

## Branch Model

### `main` Branch

- **Purpose**: Active development targeting the next Camunda release
- **Publishes to**: PyPI as dev pre-releases (e.g., `11.0.0-dev.2`, `11.0.0-dev.3`)
- **Installation**: `pip install camunda-orchestration-sdk --pre`

### `stable/<major>` Branches

- **Purpose**: Stable/maintenance releases for specific SDK major versions
- **Examples**: `stable/9`, `stable/10`
- **Publishes to**: PyPI with version-specific releases
- **Installation**: `pip install "camunda-orchestration-sdk>=9.0.0,<10.0.0"`

SDK major version tracks Camunda server minor (server 8.9 → SDK 9.x, server 8.10 → SDK 10.x).

## Version Numbering

This SDK uses standard semantic versioning:

| Commit Type | Version Bump | Example |
|-------------|--------------|---------|
| `fix:`, `perf:`, `revert:` | Patch | `9.0.0` → `9.0.1` |
| `feat:` | Minor | `9.0.x` → `9.1.0` |
| `!` before the colon (`feat!:`) | Major | `9.x.y` → `10.0.0` |

- `chore:`, `docs:`, `ci:`, `style:`, `refactor:`, `test:`, `build:` commits produce no release.

> **Important**: Mark a breaking change with `!` in the PR title (`feat!:`); PRs are squash-merged with the PR title as the commit header, so the title decides the release. python-semantic-release also reads a `BREAKING CHANGE:` footer, but the breaking-change guard rejects footers, and the other SDKs no longer read them.

## Installation Guide

### Latest Stable Release (Recommended)

```bash
pip install camunda-orchestration-sdk
```

### Specific Version Line

Pin to a specific SDK major version:

```bash
# Pin to 9.x releases
pip install "camunda-orchestration-sdk>=9.0.0,<10.0.0"
```

### Dev Pre-releases

For testing upcoming features:

```bash
pip install camunda-orchestration-sdk --pre
```

## Release Workflows

### Automated Release (`main` and `stable/**`)

Triggered on push to `main` (dev pre-releases) or `stable/**` (stable releases). Releases are
tag-only (camunda/sdk-infra#157): nothing is committed to the branch.

1. Run tests across Python versions on the committed SDK, and fail if regenerating from the
   committed spec changes any committed file (`Generation drift`)
2. Determine the next version via semantic-release; on `stable/**`, check it stays on the
   branch's major and run the API compatibility gate
3. Smoke-test a candidate wheel
4. `semantic-release version --no-commit --no-changelog`: stamp the version into
   `pyproject.toml` in the release workspace and build, tag the tested commit, push only the
   tag, and create the GitHub release
5. Smoke-test the built wheel, upload it to the GitHub release, and publish to PyPI

The committed `pyproject.toml` version is not bumped, and `CHANGELOG.md` is frozen: release
notes are on GitHub Releases. If the branch moves on during a run, the tag still goes on the
tested commit (which is on the branch), and the run queued for the newer commit releases the
rest.

### Upstream spec changes

CI and releases never fetch the spec: they use the committed `external-spec/` and
`generated/`. Upstream changes reach `main` and `stable/*` only through the **Spec sync** PR
(`.github/workflows/spec-sync.yml`, branch `spec-sync/<branch>`): it runs `make bundle-spec`
and the `regenerate` command in `.github/backport.yml`, and is titled with the conventional
commit that releases it (`chore(gen)`, `fix(gen)`, `feat(gen)` or `feat(gen)!`). Missing
examples for new operations are added on the same branch by
`agent-pr-followup-spec-sync.yml`, and `agent-auto-merge.yml` merges the PR when its policy
allows (`chore`, `fix` and `feat` on `main`; `chore` and `fix` on `stable/*`; never a
breaking change).

## Creating a New Stable Branch (Releasing a New Major Version)

When a new Camunda server minor ships (e.g. 8.11), the SDK bumps its major (e.g. 10 → 11). Follow these steps **in order**:

> **Why the extra merge?** PSR computes a stable version from the last full release in the branch's history. Stable releases are tagged on `stable/<N>`, so the previous line's releases are not reachable from `main`, and a branch cut from `main` alone computes from an old release (or one that already exists). Merging the previous line's latest release tag with `-s ours` changes no files but makes that release reachable; the `feat!:` commit then bumps it to the new major.

### 1. Create the Stable Branch and Trigger the First Release

```bash
git fetch origin --tags
git checkout -b stable/11 origin/main
# Latest full release of the previous line, e.g. v10.0.3
PREV=$(git tag --list 'v10.*' --sort=-v:refname | grep -v -- '-' | head -1)
git merge -s ours --no-ff -m "chore: record 10.x release history on stable/11" "$PREV"
# Point the SPEC_REF defaults (Makefile, generate.py, scripts/bundle-spec.sh) at
# stable/8.11, then refresh the committed spec from it and regenerate: Publish releases
# the committed SDK and never fetches.
make bundle-spec && make generate
git add -A
git commit -m "feat!: release SDK 11 for Camunda server 8.11"
uv run --group ci semantic-release --noop version --print   # must print 11.0.0
git push -u origin stable/11
```

CI runs automatically on push and publishes the first stable release (`11.0.0`) from the committed SDK, now generated from `stable/8.11`. Then add `stable/11` to `daily-branches` in `main`'s `.github/workflows/spec-sync.yml`, so its spec follows `stable/8.11` through Spec sync PRs.

### 2. Stamp the Next Major on `main`

> **Why not a `feat!:` commit?** `python-semantic-release` does not apply major bumps on prerelease branches — it only increments the dev counter. You must manually stamp the version and tag. See MAINTAINER.md § 14 for details.

Open a PR that sets `version = "12.0.0-dev.1"` in `pyproject.toml` (run `uv lock` so `uv.lock` matches). Once it is merged, tag the commit on `main` that sets the version:

```bash
git fetch origin
git tag -a v12.0.0-dev.1 -m v12.0.0-dev.1 <commit>
git push origin v12.0.0-dev.1
```

`main` then publishes `12.0.0-dev.2` onward while `stable/11` publishes `11.x.y`.

Stamp `-dev.1`, not `-dev.0`: PSR reads a `-dev.0` tag as the full release `12.0.0` and fails looking for a `v12.0.0` tag.

### 3. Update Renovate

Add the new stable branch to [.github/renovate.json](.github/renovate.json): append it to `baseBranchPatterns` and mirror the patch-only `packageRules` entry for it. Dependency updates are handled by [Mend Renovate](https://docs.renovatebot.com/) (pip/uv and GitHub Actions are auto-detected); minor updates auto-merge on green CI, stable branches receive patch updates only.

> **Important**: PSR uses SemVer-style prerelease tags (`vX.Y.Z-dev.N`), **not** PEP 440 format (`vX.Y.Z.devN`). Using the wrong format will cause PSR to ignore the tag.

## Hotfix Process

### For Current Stable Line

1. Create fix on `main`
2. Cherry-pick to the relevant `stable/<major>` branch
3. Push triggers automatic release

### For Previous Stable Lines

1. Checkout the relevant `stable/<major>` branch
2. Apply fix directly
3. Push triggers automatic release

## Commit Message Format

Use [Conventional Commits](https://www.conventionalcommits.org/):

```
<type>(<scope>)[!]: <description>

[optional body]
```

### Types

| Type | Description | Version Impact |
|------|-------------|----------------|
| `feat` | New feature | Minor |
| `fix` | Bug fix | Patch |
| `perf` | Performance improvement | Patch |
| `revert` | Revert previous commit | Patch |
| `docs` | Documentation only | No release |
| `style` | Code style (formatting) | No release |
| `refactor` | Code refactoring | No release |
| `test` | Test additions/changes | No release |
| `chore` | Maintenance tasks | No release |
| `!` before the colon (`feat!:`) | Breaking API change | Major |

## CI/CD Configuration

### Required GitHub Secrets

- `GITHUB_TOKEN`: Automatically provided, used for releases and commits

### Required GitHub Environments

- `pypi`: Environment with PyPI trusted publisher configured

### PyPI Trusted Publisher Setup

1. Go to PyPI project settings
2. Add a new trusted publisher:
   - Owner: `camunda`
   - Repository: `orchestration-cluster-api-python`
   - Workflow: `publish.yml`
   - Environment: `pypi`

## Troubleshooting

### Release Not Triggered

- Ensure commit messages follow conventional commits format
- Check that the commit type triggers a release (not `docs`, `style`, etc.)
- Verify the branch name matches workflow triggers

### Version Conflict

- Ensure git tags are in sync with PyPI versions (versions come from tags; the committed
  `pyproject.toml` version is not bumped by releases)

### PyPI Publishing Failed

- Verify trusted publisher configuration
- Check the `pypi` environment is properly configured
- Ensure OIDC token permissions are set in workflow
