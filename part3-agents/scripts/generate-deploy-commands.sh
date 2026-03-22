#!/usr/bin/env bash
# Print the exact shell commands to deploy Part 3 workspaces on a provisioned VM.
# Assumes: current directory on the VM is the repository root containing `part3-agents/`.
# Usage: bash part3-agents/scripts/generate-deploy-commands.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
cd "${REPO_ROOT}"

JSON_REL="part3-agents/openclaw-agent-entries.json"

run_py() {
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

echo "# Run on the VM from the repository root (directory that contains part3-agents/)."
echo "# Merge openclaw.json separately: bash part3-agents/scripts/update-openclaw-config.sh"
echo ""

OUT_OK=0
if run_py -c "
import json
from pathlib import Path
p = Path('part3-agents/openclaw-agent-entries.json')
data = json.loads(p.read_text(encoding='utf-8'))
agents = data.get('agents', {}).get('list', [])
for a in agents:
    aid = a.get('id')
    if not aid:
        continue
    ws = f'~/.openclaw/workspace-{aid}'
    print(f'mkdir -p {ws}')
    print(f'cp -r part3-agents/workspaces/{aid}/* {ws}/')
    print(f'chmod 444 {ws}/SOUL.md')
    print('')
print('mkdir -p ~/.openclaw/skills')
print('cp -r part3-agents/shared-skills/* ~/.openclaw/skills/')
" 2>/dev/null; then
  OUT_OK=1
elif command -v node >/dev/null 2>&1; then
  node -e "
const fs = require('fs');
const d = JSON.parse(fs.readFileSync('part3-agents/openclaw-agent-entries.json', 'utf8'));
const agents = (d.agents && d.agents.list) || [];
for (const a of agents) {
  const aid = a.id;
  if (!aid) continue;
  const ws = '~/.openclaw/workspace-' + aid;
  console.log('mkdir -p ' + ws);
  console.log('cp -r part3-agents/workspaces/' + aid + '/* ' + ws + '/');
  console.log('chmod 444 ' + ws + '/SOUL.md');
  console.log('');
}
console.log('mkdir -p ~/.openclaw/skills');
console.log('cp -r part3-agents/shared-skills/* ~/.openclaw/skills/');
" && OUT_OK=1
fi

if [[ "$OUT_OK" -ne 1 ]]; then
  echo "ERROR: need python3/py/python or node to read ${JSON_REL}" >&2
  exit 1
fi
