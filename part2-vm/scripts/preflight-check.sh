#!/usr/bin/env bash
# Run locally before any VM work. No SSH. Exits 0 only if no FAIL checks.
# Usage: bash part2-vm/scripts/preflight-check.sh
# Run from repository root (or any cwd — script resolves paths).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PART2_VM="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${PART2_VM}/.." && pwd)"
cd "${REPO_ROOT}"

PART1_REPORT="${REPO_ROOT}/build-reports/part1-router.md"
PART2_REPORT="${REPO_ROOT}/build-reports/part2-vm.md"
OPENCLAW_JSON="${PART2_VM}/config/openclaw.json"
ENV_TEMPLATE="${PART2_VM}/config/.env.template"
PART3_ENTRIES="${REPO_ROOT}/part3-agents/openclaw-agent-entries.json"
VERIFY_SH="${PART2_VM}/scripts/verify.sh"
NOTIFY_PY="${REPO_ROOT}/shared/notify.py"
MEM_CLIENT="${REPO_ROOT}/shared/mem_client.py"

PLACEHOLDER_BASEURL="ROUTER_URL_FROM_PART1_BUILD_REPORT"

FAILS=()
WARNS=()

pass() { echo "PASS: $*"; }
fail() { echo "FAIL: $*"; FAILS+=("$*"); }
warn() { echo "WARN: $*"; WARNS+=("$*"); }

echo "=== Part 2 preflight (repo: ${REPO_ROOT}) ==="
echo ""

# 1 — part1-router.md exists
if [[ -f "$PART1_REPORT" ]]; then
  pass "build-reports/part1-router.md exists"
else
  fail "build-reports/part1-router.md missing (Part 1 not done)"
fi

# 2 — ROUTER_URL in part1-router.md is not a placeholder
if [[ -f "$PART1_REPORT" ]]; then
  ROUTER_LINE=$(grep -E '^[[:space:]]*ROUTER_URL[[:space:]]*=' "$PART1_REPORT" 2>/dev/null | head -1 || true)
  if [[ -z "$ROUTER_LINE" ]]; then
    fail "no ROUTER_URL= line found in build-reports/part1-router.md"
  else
    VAL="${ROUTER_LINE#*=}"
    VAL="${VAL//\"/}"
    VAL="${VAL//\'/}"
    VAL="${VAL//[[:space:]]/}"
    LOW=$(printf '%s' "$VAL" | tr '[:upper:]' '[:lower:]')
    if [[ "$VAL" =~ ^https:// ]] && [[ "$LOW" != *placeholder* ]] && [[ "$LOW" != *your_worker* ]] && [[ "$LOW" != *part1*build*report* ]] && [[ "$LOW" != *tbd* ]] && [[ "$LOW" != *changeme* ]] && [[ "$LOW" != *xxx* ]] && [[ "$LOW" != *pending* ]]; then
      pass "ROUTER_URL in part1-router.md looks like a real URL"
    else
      fail "ROUTER_URL in part1-router.md is missing, empty, or still a placeholder (got: ${VAL:-<empty>})"
    fi
  fi
fi

# 3 — openclaw.json model.baseURL
if [[ ! -f "$OPENCLAW_JSON" ]]; then
  fail "part2-vm/config/openclaw.json missing"
else
  BASE_URL=""
  OC_REL="part2-vm/config/openclaw.json"
  if command -v jq >/dev/null 2>&1; then
    BASE_URL=$(jq -r '.model.baseURL // empty' "$OPENCLAW_JSON" 2>/dev/null || true)
  elif command -v python3 >/dev/null 2>&1; then
    BASE_URL=$(python3 -c "import json; print(json.load(open('$OC_REL',encoding='utf-8')).get('model',{}).get('baseURL',''))" 2>/dev/null || true)
  elif command -v py >/dev/null 2>&1; then
    BASE_URL=$(py -3 -c "import json; print(json.load(open('$OC_REL',encoding='utf-8')).get('model',{}).get('baseURL',''))" 2>/dev/null || true)
  elif command -v node >/dev/null 2>&1; then
    BASE_URL=$(node -e "console.log(JSON.parse(require('fs').readFileSync('part2-vm/config/openclaw.json','utf8')).model?.baseURL||'')" 2>/dev/null || true)
  fi
  if [[ -z "$BASE_URL" ]]; then
    warn "could not read model.baseURL (install jq, python3, or node); check ${OPENCLAW_JSON} manually"
  elif [[ "$BASE_URL" == "$PLACEHOLDER_BASEURL" ]]; then
    warn "part2-vm/config/openclaw.json model.baseURL is still the placeholder (run: bash part2-vm/scripts/update-router-url.sh \$ROUTER_URL)"
  else
    pass "part2-vm/config/openclaw.json baseURL is not the placeholder"
  fi
fi

# 4 — shared/notify.py
if [[ -f "$NOTIFY_PY" ]]; then
  pass "shared/notify.py exists"
else
  fail "shared/notify.py missing"
fi

# 5 — shared/mem_client.py
if [[ -f "$MEM_CLIENT" ]]; then
  pass "shared/mem_client.py exists"
else
  fail "shared/mem_client.py missing"
fi

# 6 — part3 openclaw-agent-entries.json — 5 agents
if [[ ! -f "$PART3_ENTRIES" ]]; then
  fail "part3-agents/openclaw-agent-entries.json missing"
else
  N=""
  P3_REL="part3-agents/openclaw-agent-entries.json"
  if command -v jq >/dev/null 2>&1; then
    N=$(jq '.agents.list | length' "$P3_REL" 2>/dev/null || echo 0)
  elif command -v python3 >/dev/null 2>&1; then
    N=$(python3 -c "import json; print(len(json.load(open('$P3_REL',encoding='utf-8')).get('agents',{}).get('list',[])))" 2>/dev/null || echo 0)
  elif command -v py >/dev/null 2>&1; then
    N=$(py -3 -c "import json; print(len(json.load(open('$P3_REL',encoding='utf-8')).get('agents',{}).get('list',[])))" 2>/dev/null || echo 0)
  elif command -v node >/dev/null 2>&1; then
    N=$(node -e "const d=JSON.parse(require('fs').readFileSync('part3-agents/openclaw-agent-entries.json','utf8')); console.log((d.agents&&d.agents.list||[]).length)" 2>/dev/null || echo 0)
  fi
  if [[ "$N" == "5" ]]; then
    pass "part3-agents/openclaw-agent-entries.json has 5 agents"
  else
    fail "part3-agents/openclaw-agent-entries.json must have exactly 5 agents (got ${N:-?})"
  fi
fi

# 7 — .env.template vars documented in part2-vm.md
if [[ ! -f "$ENV_TEMPLATE" ]]; then
  fail "part2-vm/config/.env.template missing"
elif [[ ! -f "$PART2_REPORT" ]]; then
  warn "build-reports/part2-vm.md missing — cannot verify env documentation"
else
  MISSING_DOC=()
  while IFS= read -r line || [[ -n "$line" ]]; do
    [[ "$line" =~ ^# ]] && continue
    [[ -z "${line//[[:space:]]/}" ]] && continue
    var="${line%%=*}"
    [[ -z "$var" ]] && continue
    if ! grep -qF "$var" "$PART2_REPORT"; then
      MISSING_DOC+=("$var")
    fi
  done <"$ENV_TEMPLATE"
  if [[ ${#MISSING_DOC[@]} -eq 0 ]]; then
    pass "all .env.template variables are mentioned in build-reports/part2-vm.md"
  else
    warn "some .env.template variables are not found in build-reports/part2-vm.md: ${MISSING_DOC[*]}"
  fi
fi

# 8 — verify.sh exists
if [[ -f "$VERIFY_SH" ]]; then
  pass "part2-vm/scripts/verify.sh exists"
else
  fail "part2-vm/scripts/verify.sh missing"
fi

echo ""
NF=${#FAILS[@]}
NW=${#WARNS[@]}

if [[ "$NF" -eq 0 ]]; then
  echo "READY TO PROVISION — all checks passed"
  if [[ "$NW" -gt 0 ]]; then
    echo "Warnings (${NW}):"
    for w in "${WARNS[@]}"; do
      echo "  - $w"
    done
  fi
  exit 0
fi

echo "NOT READY — fix ${NF} issue(s) first:"
for f in "${FAILS[@]}"; do
  echo "  - $f"
done
if [[ "$NW" -gt 0 ]]; then
  echo "Also (${NW}) warning(s):"
  for w in "${WARNS[@]}"; do
    echo "  - $w"
  done
fi
exit 1
