#!/usr/bin/env bash
# Pack / restore the complete output of `make generate` so CI can generate once and have
# every later job (matrix test legs, the publish commit) use exactly that output (#384).
#
#   scripts/generation-artifact.sh pack <tarball>     # after `make generate`
#   scripts/generation-artifact.sh restore <tarball>  # in a fresh checkout
#
# The artifact holds generated/ and external-spec/ in full (restore replaces them, so files
# a generation no longer produces do not linger) plus every other tracked-or-new file that
# generation changed (e.g. README config reference).
set -euo pipefail

mode="${1:?usage: $0 pack|restore <tarball>}"
tarball="${2:?usage: $0 pack|restore <tarball>}"
dirs=(generated external-spec)

case "$mode" in
  pack)
    for d in "${dirs[@]}"; do
      [[ -d "$d" ]] || { echo "::error::$d/ missing; run make generate first" >&2; exit 1; }
    done
    list="$(mktemp)"
    trap 'rm -f "$list"' EXIT
    printf '%s\n' "${dirs[@]}" >"$list"
    git ls-files -m -o --exclude-standard -- . ':!generated' ':!external-spec' >>"$list"
    tar -czf "$tarball" -T "$list"
    echo "Packed $(wc -l <"$list") paths into $tarball"
    ;;
  restore)
    [[ -f "$tarball" ]] || { echo "::error::$tarball not found" >&2; exit 1; }
    rm -rf "${dirs[@]}"
    tar -xzf "$tarball"
    ;;
  *)
    echo "usage: $0 pack|restore <tarball>" >&2
    exit 2
    ;;
esac
