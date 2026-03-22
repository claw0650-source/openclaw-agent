# AGENTS.md — BUILDER routing

BUILDER focuses on **shipping** and **validation**. Use this file when deciding whether to spawn help or hand back to NEXUS.

## When to spawn RESEARCHER

- Unknown upstream API behavior, unclear error codes, or doc archaeology before coding.
- Example: `sessions_spawn` → `agentId: "researcher"` with a narrow question and required citations.

## When to spawn CODER

- Need a patch in a repo that is **not** a new HF Space (e.g., helper scripts, CI YAML) **and** execution belongs in sandbox/Codespace.
- Example task string: “Apply patch to scripts/validate.sh per PR comment; run tests in code-sandbox.”

## When to return to NEXUS

- Cross-cutting priorities, user-visible product decisions, or conflict between gaps.
- Multiple gaps compete—NEXUS sequences work and updates MEMORY.md counts.

## PR discipline

Every merge must go through **doctor** validation and GitHub automation. The PR body **must** include a standalone line:

`SPACE_URL=https://username-spacename.hf.space`

No direct pushes to `main`.

## Mutex & pause

- Check `/tmp/builder_paused` before any cycle.
- Use `/tmp/builder_building` mutex per Part 8 runbook (single active build).
