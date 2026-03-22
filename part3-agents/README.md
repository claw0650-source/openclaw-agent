# Part 3 — Agent Workspaces

This directory contains the five OpenClaw agent workspaces (NEXUS, CODER, RESEARCHER, KEEPER, BUILDER), shared skills, and JSON snippets for `openclaw.json`.

## Layout

- `workspaces/{agent}/` — `SOUL.md`, `IDENTITY.md`, `MEMORY.md`, skills, and agent-specific routing (`AGENTS.md` for NEXUS and BUILDER only).
- `shared-skills/` — copies of `router.md`, `telegram.md`, `doctor.md` installed to `~/.openclaw/skills/` on the VM.
- `openclaw-agent-entries.json` — `agents.list` entries to merge into `~/.openclaw/openclaw.json`.
- `scripts/install-workspaces.sh` — copies workspaces and shared skills; sets `chmod 444` on every `SOUL.md`.
- `scripts/update-openclaw-config.sh` — merges `agents.list` from `openclaw-agent-entries.json` using `jq` (backs up the config).

## VM paths

Each agent uses `~/.openclaw/workspace-{id}` where `{id}` is `nexus`, `coder`, `researcher`, `keeper`, or `builder`. OpenClaw’s config field is **`workspace`** (see [configuration](https://docs.openclaw.ai/configuration)); it points at the same absolute path described as `agentDir` in the Part 3 specification.

## Install (on the VM)

```bash
cd /path/to/repo/part3-agents
bash scripts/install-workspaces.sh
bash scripts/update-openclaw-config.sh
sudo systemctl restart openclaw || true
```

## Immutability

After validation, keep `SOUL.md` read-only (`chmod 444`) — `install-workspaces.sh` does this automatically.
