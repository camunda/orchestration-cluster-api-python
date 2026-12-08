#!/usr/bin/env bash
# Vendor the Camunda contract golden traces from a pinned commit of
# camunda/orchestration-cluster-api-ada (issue #517). Never edit the JSON by hand:
# pass a new commit (or bump PIN below) and rerun this script.
set -euo pipefail
PIN="${1:-d9f9bb04f4169495fab79ff06b3e465b7def2b3b}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/tests/acceptance/contract_traces"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git -C "$WORK" init -q
git -C "$WORK" fetch -q --depth 1 https://github.com/camunda/orchestration-cluster-api-ada.git "$PIN"
git -C "$WORK" checkout -q FETCH_HEAD -- spec/traces spec/schema.json
rm -rf "$DEST"
mkdir -p "$DEST"
cp "$WORK"/spec/traces/*.json "$DEST/"
cp "$WORK/spec/schema.json" "$DEST/schema.json"
echo "$PIN" > "$DEST/PINNED_COMMIT"
echo "Vendored contract traces from camunda/orchestration-cluster-api-ada@$PIN"
