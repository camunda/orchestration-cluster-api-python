#!/usr/bin/env bash
# Vendor the Camunda contract golden traces from a pinned commit of
# camunda/orchestration-cluster-api-ada (issue #517). Never edit the JSON by hand:
# pass a new commit (or bump PIN below) and rerun this script.
#
# Only the trace files this SDK replays are vendored (TRACES below). Ada can ship a
# machine before this SDK adopts it; add its file here in the change that replays it
# (tests/acceptance/test_contract_traces.py checks the two lists match).
set -euo pipefail
PIN="${1:-371e430410ed001c61f857a2ef39a5f9f2651c61}"
TRACES=(
  auth.json
  backpressure.json
  defaults.json
  falcon_link.json
  handler.json
  http_gate.json
  initiation.json
  lease.json
  poll.json
  retry.json
  rpc_gate.json
  settle.json
  slots.json
  transport_pool.json
)
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/tests/acceptance/contract_traces"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
git -C "$WORK" init -q
git -C "$WORK" fetch -q --depth 1 https://github.com/camunda/orchestration-cluster-api-ada.git "$PIN"
git -C "$WORK" checkout -q FETCH_HEAD -- spec/traces spec/schema.json
rm -rf "$DEST"
mkdir -p "$DEST"
for f in "${TRACES[@]}"; do
  cp "$WORK/spec/traces/$f" "$DEST/$f"
done
cp "$WORK/spec/schema.json" "$DEST/schema.json"
echo "$PIN" > "$DEST/PINNED_COMMIT"
echo "Vendored contract traces from camunda/orchestration-cluster-api-ada@$PIN"
