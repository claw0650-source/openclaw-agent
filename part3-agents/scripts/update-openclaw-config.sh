#!/usr/bin/env bash
set -euo pipefail

# Append Part 3 agent entries to ~/.openclaw/openclaw.json (merges agents.list).
# Requires: jq
# Backs up the config before writing.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG="${OPENCLAW_CONFIG:-$HOME/.openclaw/openclaw.json}"
ENTRIES="${ROOT}/openclaw-agent-entries.json"

if ! command -v jq >/dev/null 2>&1; then
  echo "ERROR: jq is required to merge JSON safely." >&2
  exit 1
fi

if [[ ! -f "$CONFIG" ]]; then
  echo "ERROR: config not found: $CONFIG" >&2
  exit 1
fi

if [[ ! -f "$ENTRIES" ]]; then
  echo "ERROR: entries not found: $ENTRIES" >&2
  exit 1
fi

TS="$(date +%s)"
cp -a "$CONFIG" "${CONFIG}.bak.part3.${TS}"

jq -s '
  .[0] as $cfg |
  .[1].agents.list as $add |
  $cfg
  | .agents = (.agents // {})
  | .agents.list = ((.agents.list // []) + $add)
' "$CONFIG" "$ENTRIES" > "${CONFIG}.tmp"

mv "${CONFIG}.tmp" "$CONFIG"
echo "Updated $CONFIG (backup: ${CONFIG}.bak.part3.${TS})"
