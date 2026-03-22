#!/usr/bin/env bash
# Validate merged openclaw.json after Part 3 agent merge.
# Usage: bash validate-merged-config.sh [path/to/openclaw.json]
# Default: <repo>/part2-vm/config/openclaw.json
# Exits 1 if any check FAIL (WARN does not fail).
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${REPO_ROOT}"

DEFAULT_CFG="${REPO_ROOT}/part2-vm/config/openclaw.json"
CONFIG="${1:-$DEFAULT_CFG}"

if [[ ! -f "$CONFIG" ]]; then
  echo "FAIL: config file not found: $CONFIG"
  exit 1
fi

export CONFIG_PATH="$CONFIG"

validate_with_python() {
  if command -v python3 >/dev/null 2>&1; then
    python3 - <<'PY'
import json, os, sys
path = os.environ["CONFIG_PATH"]
try:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
except Exception as e:
    print("FAIL: File is valid JSON")
    print("  (%s)" % e)
    sys.exit(1)

fail = False

if d.get("gateway", {}).get("bind") != "loopback":
    print('FAIL: gateway.bind == "loopback" (got %r)' % d.get("gateway", {}).get("bind"))
    fail = True
else:
    print('PASS: gateway.bind == "loopback"')

ask = None
tools = d.get("tools")
if isinstance(tools, dict):
    exec_ = tools.get("exec")
    if isinstance(exec_, dict):
        ask = exec_.get("ask")
if ask != "off":
    print('FAIL: tools.exec.ask == "off" (got %r)' % ask)
    fail = True
else:
    print('PASS: tools.exec.ask == "off"')

lst = d.get("agents", {}).get("list")
if not isinstance(lst, list) or len(lst) != 5:
    print("FAIL: agents list contains exactly 5 entries (got %r)" % (len(lst) if isinstance(lst, list) else None))
    fail = True
else:
    print("PASS: agents list contains exactly 5 entries")

ids = [x.get("id") for x in lst] if isinstance(lst, list) else []
want = {"nexus", "coder", "researcher", "keeper", "builder"}
if set(ids) != want:
    print("FAIL: agent IDs are nexus,coder,researcher,keeper,builder (got %r)" % ids)
    fail = True
else:
    print("PASS: agent IDs are nexus,coder,researcher,keeper,builder")

base = d.get("model", {}).get("baseURL") if isinstance(d.get("model"), dict) else None
placeholder = "ROUTER_URL_FROM_PART1_BUILD_REPORT"
if base == placeholder:
    print("WARN: model.baseURL is still the placeholder string (set Part 1 router URL)")
else:
    print("PASS: model.baseURL is not the placeholder string")

print("PASS: File is valid JSON")

sys.exit(1 if fail else 0)
PY
    return $?
  elif command -v py >/dev/null 2>&1; then
    py -3 - <<'PY'
import json, os, sys
path = os.environ["CONFIG_PATH"]
try:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
except Exception as e:
    print("FAIL: File is valid JSON")
    print("  (%s)" % e)
    sys.exit(1)

fail = False

if d.get("gateway", {}).get("bind") != "loopback":
    print('FAIL: gateway.bind == "loopback" (got %r)' % d.get("gateway", {}).get("bind"))
    fail = True
else:
    print('PASS: gateway.bind == "loopback"')

ask = None
tools = d.get("tools")
if isinstance(tools, dict):
    exec_ = tools.get("exec")
    if isinstance(exec_, dict):
        ask = exec_.get("ask")
if ask != "off":
    print('FAIL: tools.exec.ask == "off" (got %r)' % ask)
    fail = True
else:
    print('PASS: tools.exec.ask == "off"')

lst = d.get("agents", {}).get("list")
if not isinstance(lst, list) or len(lst) != 5:
    print("FAIL: agents list contains exactly 5 entries (got %r)" % (len(lst) if isinstance(lst, list) else None))
    fail = True
else:
    print("PASS: agents list contains exactly 5 entries")

ids = [x.get("id") for x in lst] if isinstance(lst, list) else []
want = {"nexus", "coder", "researcher", "keeper", "builder"}
if set(ids) != want:
    print("FAIL: agent IDs are nexus,coder,researcher,keeper,builder (got %r)" % ids)
    fail = True
else:
    print("PASS: agent IDs are nexus,coder,researcher,keeper,builder")

base = d.get("model", {}).get("baseURL") if isinstance(d.get("model"), dict) else None
placeholder = "ROUTER_URL_FROM_PART1_BUILD_REPORT"
if base == placeholder:
    print("WARN: model.baseURL is still the placeholder string (set Part 1 router URL)")
else:
    print("PASS: model.baseURL is not the placeholder string")

print("PASS: File is valid JSON")

sys.exit(1 if fail else 0)
PY
    return $?
  elif command -v python >/dev/null 2>&1; then
    python - <<'PY'
import json, os, sys
path = os.environ["CONFIG_PATH"]
try:
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
except Exception as e:
    print("FAIL: File is valid JSON")
    print("  (%s)" % e)
    sys.exit(1)

fail = False

if d.get("gateway", {}).get("bind") != "loopback":
    print('FAIL: gateway.bind == "loopback" (got %r)' % d.get("gateway", {}).get("bind"))
    fail = True
else:
    print('PASS: gateway.bind == "loopback"')

ask = None
tools = d.get("tools")
if isinstance(tools, dict):
    exec_ = tools.get("exec")
    if isinstance(exec_, dict):
        ask = exec_.get("ask")
if ask != "off":
    print('FAIL: tools.exec.ask == "off" (got %r)' % ask)
    fail = True
else:
    print('PASS: tools.exec.ask == "off"')

lst = d.get("agents", {}).get("list")
if not isinstance(lst, list) or len(lst) != 5:
    print("FAIL: agents list contains exactly 5 entries (got %r)" % (len(lst) if isinstance(lst, list) else None))
    fail = True
else:
    print("PASS: agents list contains exactly 5 entries")

ids = [x.get("id") for x in lst] if isinstance(lst, list) else []
want = {"nexus", "coder", "researcher", "keeper", "builder"}
if set(ids) != want:
    print("FAIL: agent IDs are nexus,coder,researcher,keeper,builder (got %r)" % ids)
    fail = True
else:
    print("PASS: agent IDs are nexus,coder,researcher,keeper,builder")

base = d.get("model", {}).get("baseURL") if isinstance(d.get("model"), dict) else None
placeholder = "ROUTER_URL_FROM_PART1_BUILD_REPORT"
if base == placeholder:
    print("WARN: model.baseURL is still the placeholder string (set Part 1 router URL)")
else:
    print("PASS: model.baseURL is not the placeholder string")

print("PASS: File is valid JSON")

sys.exit(1 if fail else 0)
PY
    return $?
  fi
  return 127
}

validate_with_jq() {
  command -v jq >/dev/null 2>&1 || return 127
  jq empty "$CONFIG" 2>/dev/null || {
    echo "FAIL: File is valid JSON"
    return 1
  }
  local fail=0
  if ! jq -e '.gateway.bind == "loopback"' "$CONFIG" >/dev/null 2>&1; then
    echo 'FAIL: gateway.bind == "loopback" (got '"$(jq -r '.gateway.bind // "null"' "$CONFIG")"')'
    fail=1
  else
    echo 'PASS: gateway.bind == "loopback"'
  fi
  if ! jq -e '.tools.exec.ask == "off"' "$CONFIG" >/dev/null 2>&1; then
    echo 'FAIL: tools.exec.ask == "off" (got '"$(jq -r '.tools.exec.ask // "null"' "$CONFIG")"')'
    fail=1
  else
    echo 'PASS: tools.exec.ask == "off"'
  fi
  if ! jq -e '(.agents.list | length) == 5' "$CONFIG" >/dev/null 2>&1; then
    echo "FAIL: agents list contains exactly 5 entries"
    fail=1
  else
    echo "PASS: agents list contains exactly 5 entries"
  fi
  if ! jq -e '(.agents.list | map(.id) | sort) == ["builder","coder","keeper","nexus","researcher"]' "$CONFIG" >/dev/null 2>&1; then
    echo "FAIL: agent IDs are nexus,coder,researcher,keeper,builder (got $(jq -c '[.agents.list[].id]' "$CONFIG"))"
    fail=1
  else
    echo "PASS: agent IDs are nexus,coder,researcher,keeper,builder"
  fi
  base=$(jq -r '.model.baseURL // ""' "$CONFIG")
  if [[ "$base" == "ROUTER_URL_FROM_PART1_BUILD_REPORT" ]]; then
    echo "WARN: model.baseURL is still the placeholder string (set Part 1 router URL)"
  else
    echo "PASS: model.baseURL is not the placeholder string"
  fi
  echo "PASS: File is valid JSON"
  return "$fail"
}

validate_with_node() {
  command -v node >/dev/null 2>&1 || return 127
  node - <<'NODE'
const fs = require('fs');
const path = process.env.CONFIG_PATH;
let d;
try {
  d = JSON.parse(fs.readFileSync(path, 'utf8'));
} catch (e) {
  console.log('FAIL: File is valid JSON');
  console.log('  (' + e.message + ')');
  process.exit(1);
}
let fail = false;
if (d.gateway?.bind !== 'loopback') {
  console.log('FAIL: gateway.bind == "loopback" (got ' + JSON.stringify(d.gateway?.bind) + ')');
  fail = true;
} else {
  console.log('PASS: gateway.bind == "loopback"');
}
const ask = d.tools?.exec?.ask;
if (ask !== 'off') {
  console.log('FAIL: tools.exec.ask == "off" (got ' + JSON.stringify(ask) + ')');
  fail = true;
} else {
  console.log('PASS: tools.exec.ask == "off"');
}
const lst = d.agents?.list;
if (!Array.isArray(lst) || lst.length !== 5) {
  console.log('FAIL: agents list contains exactly 5 entries (got ' + (lst ? lst.length : null) + ')');
  fail = true;
} else {
  console.log('PASS: agents list contains exactly 5 entries');
}
const ids = lst.map((x) => x.id);
const want = new Set(['nexus','coder','researcher','keeper','builder']);
const got = new Set(ids);
if (want.size !== got.size || [...want].some((x) => !got.has(x))) {
  console.log('FAIL: agent IDs are nexus,coder,researcher,keeper,builder (got ' + JSON.stringify(ids) + ')');
  fail = true;
} else {
  console.log('PASS: agent IDs are nexus,coder,researcher,keeper,builder');
}
const base = d.model?.baseURL;
const placeholder = 'ROUTER_URL_FROM_PART1_BUILD_REPORT';
if (base === placeholder) {
  console.log('WARN: model.baseURL is still the placeholder string (set Part 1 router URL)');
} else {
  console.log('PASS: model.baseURL is not the placeholder string');
}
console.log('PASS: File is valid JSON');
process.exit(fail ? 1 : 0);
NODE
}

validate_with_python
rc=$?
if [[ "$rc" -eq 0 ]]; then exit 0; fi
if [[ "$rc" -eq 1 ]]; then exit 1; fi

validate_with_jq
rc=$?
if [[ "$rc" -eq 0 ]]; then exit 0; fi
if [[ "$rc" -eq 1 ]]; then exit 1; fi

validate_with_node
rc=$?
if [[ "$rc" -eq 0 ]]; then exit 0; fi
if [[ "$rc" -eq 1 ]]; then exit 1; fi

echo "ERROR: need python3/py/python, jq, or node to validate $CONFIG" >&2
exit 1
