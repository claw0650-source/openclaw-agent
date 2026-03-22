#!/usr/bin/env bash
set -euo pipefail

# Install OpenClaw Part 3 workspaces onto this machine (intended: Azure VM).
# Does NOT modify openclaw.json — use scripts/update-openclaw-config.sh after this.
# Usage: from repo, bash part3-agents/scripts/install-workspaces.sh

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST_ROOT="${OPENCLAW_HOME:-$HOME}/.openclaw"

install_one() {
  local name="$1"
  local src="${ROOT}/workspaces/${name}"
  local dest="${DEST_ROOT}/workspace-${name}"

  if [[ ! -d "$src" ]]; then
    echo "ERROR: missing source directory: $src" >&2
    return 1
  fi

  mkdir -p "$dest"
  cp -a "${src}/." "${dest}/"
  chmod 444 "${dest}/SOUL.md"
  echo "OK  installed ${dest} (SOUL.md -> 0444)"
}

for agent in nexus coder researcher keeper builder; do
  install_one "$agent"
done

# Shared skills visible to all agents (managed skills directory)
SKILL_DEST="${DEST_ROOT}/skills"
mkdir -p "${SKILL_DEST}"
if [[ -d "${ROOT}/shared-skills" ]]; then
  cp -a "${ROOT}/shared-skills/." "${SKILL_DEST}/"
  echo "OK  synced shared skills -> ${SKILL_DEST}"
fi

echo "All five workspaces installed under ${DEST_ROOT}/workspace-*"
