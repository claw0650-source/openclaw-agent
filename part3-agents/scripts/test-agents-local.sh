#!/usr/bin/env bash
# Local validation for Part 3 agent workspaces (no VM required).
# Run from repository root: bash part3-agents/scripts/test-agents-local.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PART3_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${PART3_ROOT}/.." && pwd)"
cd "${REPO_ROOT}"

FAIL=0
pass() { echo "PASS: $*"; }
fail() { echo "FAIL: $*" >&2; FAIL=1; }

echo "=== Part 3 local validation (cwd: ${REPO_ROOT}) ==="

# --- 1) SOUL.md exist and word count > 300 each ---
echo ""
echo "--- Check 1: SOUL.md files exist and word count > 300 ---"
if ! wc -w "${PART3_ROOT}"/workspaces/*/SOUL.md 2>/dev/null; then
  fail "wc -w on SOUL.md files"
else
  for soul in "${PART3_ROOT}"/workspaces/*/SOUL.md; do
    wcount=$(wc -w < "$soul" | tr -d ' ')
    agent=$(basename "$(dirname "$soul")")
    if [[ "$wcount" -gt 300 ]]; then
      pass "SOUL.md word count for ${agent}: ${wcount} (>300)"
    else
      fail "SOUL.md word count for ${agent}: ${wcount} (need >300)"
    fi
  done
fi

# --- 2) Required phrases in SOUL.md ---
echo ""
echo "--- Check 2: Required phrases in SOUL.md ---"
check_grep() {
  local label="$1"
  local pattern="$2"
  local file="$3"
  if grep -q "$pattern" "$file"; then
    pass "grep '$pattern' → ${file##*/}"
  else
    fail "missing pattern '$pattern' in $file"
  fi
}

check_grep "nexus" 'NEVER run exec' "${PART3_ROOT}/workspaces/nexus/SOUL.md"
check_grep "coder" 'NEVER use exec on the VM directly' "${PART3_ROOT}/workspaces/coder/SOUL.md"
check_grep "researcher" 'NEVER writes files' "${PART3_ROOT}/workspaces/researcher/SOUL.md"
check_grep "keeper" 'NEVER run exec' "${PART3_ROOT}/workspaces/keeper/SOUL.md"
check_grep "builder" 'NEVER push to main directly' "${PART3_ROOT}/workspaces/builder/SOUL.md"

# --- 3) Skill files: all workspaces/*/skills/*.md and shared-skills/*.md, each >150 words ---
echo ""
echo "--- Check 3: Skill files (>150 words each) ---"
WS_COUNT=0
while IFS= read -r -d '' f; do
  WS_COUNT=$((WS_COUNT + 1))
  wcount=$(wc -w < "$f" | tr -d ' ')
  if [[ "$wcount" -gt 150 ]]; then
    pass "skills $(basename "$(dirname "$(dirname "$f")")")/$(basename "$f"): ${wcount} words"
  else
    fail "skill $f: ${wcount} words (need >150)"
  fi
done < <(find "${PART3_ROOT}/workspaces" -type f -path '*/skills/*.md' -print0 | sort -z)

SH_COUNT=0
while IFS= read -r -d '' f; do
  SH_COUNT=$((SH_COUNT + 1))
  wcount=$(wc -w < "$f" | tr -d ' ')
  if [[ "$wcount" -gt 150 ]]; then
    pass "shared-skills/$(basename "$f"): ${wcount} words"
  else
    fail "skill $f: ${wcount} words (need >150)"
  fi
done < <(find "${PART3_ROOT}/shared-skills" -type f -name '*.md' -print0 2>/dev/null | sort -z)

TOTAL_SKILLS=$((WS_COUNT + SH_COUNT))
if [[ "$WS_COUNT" -eq 13 && "$SH_COUNT" -eq 3 ]]; then
  pass "skill file counts: ${WS_COUNT} workspace + ${SH_COUNT} shared = ${TOTAL_SKILLS} total"
else
  fail "expected 13 workspace skill files and 3 shared-skills files, got workspace=${WS_COUNT} shared=${SH_COUNT}"
fi

# --- 4) openclaw-agent-entries.json: valid JSON, exactly 5 agent entries in agents.list ---
echo ""
echo "--- Check 4: openclaw-agent-entries.json ---"
py_run() {
  if command -v python3 >/dev/null 2>&1; then
    python3 "$@"
  elif command -v py >/dev/null 2>&1; then
    py -3 "$@"
  elif command -v python >/dev/null 2>&1; then
    python "$@"
  else
    return 127
  fi
}
JSON_OK=0
if py_run -c "
import json
from pathlib import Path
p = Path('part3-agents/openclaw-agent-entries.json')
d = json.loads(p.read_text(encoding='utf-8'))
lst = d.get('agents', {}).get('list', [])
assert isinstance(lst, list), 'agents.list must be a list'
assert len(lst) == 5, f'expected 5 entries, got {len(lst)}'
ids = [x.get('id') for x in lst]
assert len(set(ids)) == 5, 'duplicate agent ids'
" 2>/dev/null; then
  JSON_OK=1
elif command -v jq >/dev/null 2>&1; then
  n=$(jq '.agents.list | length' "${PART3_ROOT}/openclaw-agent-entries.json")
  if [[ "$n" -eq 5 ]] && jq -e '.agents.list | map(.id) | unique | length == 5' "${PART3_ROOT}/openclaw-agent-entries.json" >/dev/null 2>&1; then
    JSON_OK=1
  fi
elif command -v node >/dev/null 2>&1; then
  if node -e "
const fs=require('fs');
const d=JSON.parse(fs.readFileSync('part3-agents/openclaw-agent-entries.json','utf8'));
const L=d.agents&&d.agents.list;
if(!Array.isArray(L)||L.length!==5) process.exit(1);
const ids=L.map(x=>x.id);
if(new Set(ids).size!==5) process.exit(1);
" 2>/dev/null; then
    JSON_OK=1
  fi
fi
if [[ "$JSON_OK" -eq 1 ]]; then
  pass "JSON valid; agents.list has exactly 5 entries"
else
  fail "openclaw-agent-entries.json validation (need python3/py/python or jq)"
fi

# --- 5) install-workspaces.sh: chmod 444 for all 5 agents ---
echo ""
echo "--- Check 5: install-workspaces.sh chmod 444 ---"
INSTALL_SH="${PART3_ROOT}/scripts/install-workspaces.sh"
c=$(grep -c 'chmod 444' "$INSTALL_SH" || true)
if [[ "${c}" -ge 5 ]]; then
  pass "grep -c 'chmod 444' install-workspaces.sh → ${c} (>=5)"
elif [[ "${c}" -ge 1 ]] && grep -q 'for agent in nexus coder researcher keeper builder' "$INSTALL_SH" && grep -q 'chmod 444' "$INSTALL_SH" && grep -q 'SOUL.md' "$INSTALL_SH"; then
  pass "chmod 444 applied inside loop over 5 agents (single line; covers all SOUL.md)"
else
  fail "chmod 444: count=${c}, expected >=5 literal lines OR one chmod in 5-agent loop"
fi

echo ""
if [[ "$FAIL" -ne 0 ]]; then
  echo "=== RESULT: FAIL (${FAIL} check(s) failed) ==="
  exit 1
fi
echo "=== RESULT: PASS (all checks) ==="
exit 0
