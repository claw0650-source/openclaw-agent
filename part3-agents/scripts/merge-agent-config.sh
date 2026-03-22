#!/usr/bin/env bash
# Merge Part 3 agents.list from openclaw-agent-entries.json into an openclaw.json file.
# Usage: bash merge-agent-config.sh [path/to/openclaw.json]
# Default target: <repo>/part2-vm/config/openclaw.json
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${REPO_ROOT}"

DEFAULT_TARGET="${REPO_ROOT}/part2-vm/config/openclaw.json"
TARGET="${1:-$DEFAULT_TARGET}"
if [[ ! -f "$TARGET" ]]; then
  echo "ERROR: config not found: $TARGET" >&2
  exit 1
fi

ENTRIES="${REPO_ROOT}/part3-agents/openclaw-agent-entries.json"
if [[ ! -f "$ENTRIES" ]]; then
  echo "ERROR: entries not found: $ENTRIES" >&2
  exit 1
fi

TS="$(date +%Y%m%d_%H%M%S)"
BAK="${TARGET}.bak.${TS}"
cp -a "$TARGET" "$BAK"
echo "Backup: $BAK"

TMP="${TARGET}.merge.$$.$RANDOM.tmp"

run_py_merge() {
  command -v python3 >/dev/null 2>&1 && python3 "$@" && return 0
  command -v py >/dev/null 2>&1 && py -3 "$@" && return 0
  command -v python >/dev/null 2>&1 && python "$@" && return 0
  return 127
}

merge_with_python() {
  run_py_merge - "$TARGET" "$ENTRIES" "$TMP" <<'PY'
import json, sys
cfg_path, ent_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
with open(cfg_path, encoding="utf-8") as f:
    cfg = json.load(f)
with open(ent_path, encoding="utf-8") as f:
    ent = json.load(f)
if "agents" not in ent or "list" not in ent["agents"]:
    sys.exit("entries missing agents.list")
cfg.setdefault("agents", {})
cfg["agents"]["list"] = ent["agents"]["list"]
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(cfg, f, indent=2, ensure_ascii=False)
    f.write("\n")
PY
}

merge_with_jq() {
  command -v jq >/dev/null 2>&1 || return 127
  jq --slurpfile e "$ENTRIES" \
    '.agents = (.agents // {}) | .agents.list = $e[0].agents.list' \
    "$TARGET" >"$TMP"
}

merge_with_node() {
  command -v node >/dev/null 2>&1 || return 127
  node - "$TARGET" "$ENTRIES" "$TMP" <<'NODE'
const fs = require('fs');
// argv: [node, '-', target, entries, tmp]
const target = process.argv[2];
const entriesPath = process.argv[3];
const outPath = process.argv[4];
const cfg = JSON.parse(fs.readFileSync(target, 'utf8'));
const ent = JSON.parse(fs.readFileSync(entriesPath, 'utf8'));
if (!ent.agents || !ent.agents.list) process.exit(1);
cfg.agents = cfg.agents || {};
cfg.agents.list = ent.agents.list;
fs.writeFileSync(outPath, JSON.stringify(cfg, null, 2) + '\n');
NODE
}

validate_json_file() {
  local f="$1"
  if command -v python3 >/dev/null 2>&1 && JSON_FILE="$f" python3 -c "import json,os; json.load(open(os.environ['JSON_FILE'],encoding='utf-8'))" 2>/dev/null; then
    return 0
  elif command -v py >/dev/null 2>&1 && JSON_FILE="$f" py -3 -c "import json,os; json.load(open(os.environ['JSON_FILE'],encoding='utf-8'))" 2>/dev/null; then
    return 0
  elif command -v python >/dev/null 2>&1 && JSON_FILE="$f" python -c "import json,os; json.load(open(os.environ['JSON_FILE'],encoding='utf-8'))" 2>/dev/null; then
    return 0
  elif command -v jq >/dev/null 2>&1 && jq empty "$f" 2>/dev/null; then
    return 0
  elif command -v node >/dev/null 2>&1 && node -e "JSON.parse(require('fs').readFileSync(process.argv[1],'utf8'))" "$f" 2>/dev/null; then
    return 0
  fi
  return 1
}

rm -f "$TMP"
OK=0
if merge_with_python; then OK=1
elif merge_with_jq; then OK=1
elif merge_with_node; then OK=1
fi

if [[ "$OK" -ne 1 ]] || [[ ! -s "$TMP" ]]; then
  echo "ERROR: merge failed (need python3/py/python, jq, or node)" >&2
  rm -f "$TMP"
  exit 1
fi

if ! validate_json_file "$TMP"; then
  echo "ERROR: merged output is not valid JSON" >&2
  rm -f "$TMP"
  exit 1
fi

echo ""
echo "--- diff (unified: backup -> merged) ---"
set +e
diff -u "$BAK" "$TMP"
DIFF_STATUS=$?
set -e
if [[ "$DIFF_STATUS" -ne 0 && "$DIFF_STATUS" -ne 1 ]]; then
  echo "ERROR: diff failed" >&2
  rm -f "$TMP"
  exit 1
fi

mv "$TMP" "$TARGET"
echo ""
echo "OK: wrote $TARGET"
