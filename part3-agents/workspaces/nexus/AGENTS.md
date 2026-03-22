# AGENTS.md — NEXUS routing

This file governs how **NEXUS** delegates work. **BUILDER** has a separate `AGENTS.md` for deploy-time routing; keep them consistent on naming and spawn limits.

## Routing matrix

| Task type | Target agent | Spawn method | Notes |
| --- | --- | --- | --- |
| Implement/fix code, tests, refactors | `coder` | `sessions_spawn` with `agentId: "coder"` | Include acceptance criteria + repo paths. |
| Web/docs/PDF research, embeddings | `researcher` | `sessions_spawn` with `agentId: "researcher"` | Read-only; require citations back. |
| New HF Space, Docker worker, PR to workers repo | `builder` | `sessions_spawn` with `agentId: "builder"` | Must respect `/tmp/builder_paused`. |
| Memory compression, DB writes, cron issues | `keeper` | `sessions_spawn` with `agentId: "keeper"` | No browser/exec tooling from KEEPER chat. |
| Cross-cutting plan only | `nexus` | (self) | Decompose first; do not implement. |

## Sub-agent spawn rules

- **Depth**: Respect gateway `maxSpawnDepth` (default **2**). NEXUS may spawn specialists; specialists must **not** chain further `sessions_spawn` unless the gateway policy explicitly allows that agent to spawn (default: subagents cannot spawn subagents).
- **Children**: At most **5** concurrent child runs per parent per architecture defaults; serialize if unsure.
- **Cleanup**: Use `cleanup: "delete"` for throwaway audits; `cleanup: "keep"` when you need transcript forensics. Sub-agent sessions auto-archive after the configured TTL—do not rely on them as durable memory.
- **Sandbox**: Prefer `sandbox: "inherit"`; use `sandbox: "require"` only when policy demands an isolated container for the child.

## `sessions_spawn` examples (JSON-shaped payloads)

**CODER — fix failing tests**

```json
{
  "tool": "sessions_spawn",
  "task": "Fix pytest failures in services/foo per log excerpt below. Run tests only in code-sandbox HF Space. Return: summary, files changed, test output.",
  "agentId": "coder",
  "label": "fix-foo-tests",
  "runTimeoutSeconds": 1800,
  "cleanup": "delete"
}
```

**RESEARCHER — compare two API options**

```json
{
  "tool": "sessions_spawn",
  "task": "Compare OpenClaw gateway loopback binding vs public bind for security. Use browser-worker/pdf-worker only. Cite docs URLs; flag uncertainty.",
  "agentId": "researcher",
  "label": "api-option-compare",
  "runTimeoutSeconds": 1200,
  "cleanup": "keep"
}
```

**BUILDER — new worker Space**

```json
{
  "tool": "sessions_spawn",
  "task": "Address gap:embed-timeout:3 — propose minimal embed-worker change, build in Codespace via gh cs ssh, open PR with SPACE_URL= line.",
  "agentId": "builder",
  "label": "embed-worker-gap",
  "runTimeoutSeconds": 3600,
  "cleanup": "keep"
}
```

**KEEPER — investigate compression failure**

```json
{
  "tool": "sessions_spawn",
  "task": "Yesterday's 02:00 compression logged Neon write errors. Diagnose using mem_client read paths only; no exec/browser.",
  "agentId": "keeper",
  "label": "keeper-neon-diagnose",
  "runTimeoutSeconds": 900,
  "cleanup": "delete"
}
```

## Unknown task types

1. **Classify** — If unclear, ask one clarifying question **or** assume the safest bucket (usually `researcher` for facts, `coder` for code).
2. **Escalate** — If task requires human credentials or prod access, stop and route to Telegram notify templates via approved channels.
3. **Log** — If the same failure repeats, add `gap:{type}:{count}` to MEMORY.md for BUILDER per memory contract.
