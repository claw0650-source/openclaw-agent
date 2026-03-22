# Part 3 Build Report — Agent Workspaces

Generated: 2026-03-22

Status: COMPLETE (artefacts in-repo; VM integration tests not run in this session)

## Exact agent IDs (lowercase)

`nexus`, `coder`, `researcher`, `keeper`, `builder`

## Workspace paths on VM

| Agent | Path |
| --- | --- |
| nexus | `~/.openclaw/workspace-nexus` |
| coder | `~/.openclaw/workspace-coder` |
| researcher | `~/.openclaw/workspace-researcher` |
| keeper | `~/.openclaw/workspace-keeper` |
| builder | `~/.openclaw/workspace-builder` |

OpenClaw config uses the `workspace` field per [Configuration](https://docs.openclaw.ai/configuration); it targets the same directories specified as `~/.openclaw/workspace-{id}` in the Part 3 contract.

## SOUL.md word counts

| Agent | Words |
| --- | ---: |
| nexus | 414 |
| coder | 434 |
| researcher | 422 |
| keeper | 334 |
| builder | 401 |

## Skills installed per agent

**nexus** (`workspaces/nexus/skills/`)

- `router.md`
- `telegram.md`
- `doctor.md`

**coder** (`workspaces/coder/skills/`)

- `coding.md`
- `testing.md`
- `debug.md`
- `fim.md`

**researcher** (`workspaces/researcher/skills/`)

- `research.md`
- `summarize.md`

**keeper** (`workspaces/keeper/skills/`)

- `memory.md`
- `compress.md`

**builder** (`workspaces/builder/skills/`)

- `deploy.md`
- `self-grow.md`

**Shared** (`shared-skills/` → copied to `~/.openclaw/skills/` by `install-workspaces.sh`)

- `router.md`
- `telegram.md`
- `doctor.md`

## Model strings in `openclaw-agent-entries.json` (exact)

| Agent | Model string |
| --- | --- |
| nexus | `anthropic/claude-sonnet-4-6` |
| coder | `mistral/codestral-latest` |
| researcher | `fireworks/qwen3-235b-a22b-instruct` |
| keeper | `snowflake/mistral-7b` |
| builder | `snowflake/llama3.3-70b` |

Codestral is routed to the dedicated endpoint in production via gateway/provider config (`codestral.mistral.ai`); the catalog string above names the model id for OpenClaw.

## Template repos used for each SOUL.md

Source repository: [mergisi/awesome-openclaw-agents](https://github.com/mergisi/awesome-openclaw-agents) (starting points, heavily adapted to OpenClaw Part 3 tool boundaries).

| Agent | Primary template path | Notes |
| --- | --- | --- |
| nexus | `agents/productivity/orion/SOUL.md` | Coordinator/orchestrator structure |
| coder | `agents/development/test-writer/SOUL.md` | Engineering discipline; merged with Part 3 Codestral/FIM rules |
| researcher | `agents/data/survey-analyzer/SOUL.md` | Analyst-style evidence rigor |
| keeper | `agents/data/sql-assistant/SOUL.md` | DB-adjacent tone; adapted to six-DB + cron architecture |
| builder | `agents/devops/deploy-guardian/SOUL.md` | Deploy/CI watchdog framing; adapted to HF + PR + doctor flow |

Routing table patterns: [shenhao-stu/openclaw-agents](https://github.com/shenhao-stu/openclaw-agents) `agents.yaml` (agent ids, roles, workspace layout) informed `AGENTS.md` structure.

## `sessions_spawn` syntax — NEXUS → each specialist

Parameters follow [Session tools](https://docs.openclaw.ai/concepts/session-tool.md) (`sessions_spawn`).

**CODER**

```json
{
  "task": "Implement <X> with tests in code-sandbox only. Acceptance: …",
  "agentId": "coder",
  "label": "task-coder",
  "runTimeoutSeconds": 1800,
  "cleanup": "delete"
}
```

**RESEARCHER**

```json
{
  "task": "Research <Y> via browser/embed/pdf HF workers only; cite all sources.",
  "agentId": "researcher",
  "label": "task-researcher",
  "runTimeoutSeconds": 1200,
  "cleanup": "keep"
}
```

**BUILDER**

```json
{
  "task": "Close gap from MEMORY.md — build HF worker + open PR with SPACE_URL line.",
  "agentId": "builder",
  "label": "task-builder",
  "runTimeoutSeconds": 3600,
  "cleanup": "keep"
}
```

**KEEPER**

```json
{
  "task": "Investigate compression/DB issue using mem_client paths; no exec/browser.",
  "agentId": "keeper",
  "label": "task-keeper",
  "runTimeoutSeconds": 900,
  "cleanup": "delete"
}
```

## MEMORY.md gap format (BUILDER)

Single-line token:

`gap:{type}:{count}`

Example: `gap:embed-timeout:3`

- **type**: short kebab-case identifier for the missing/failing capability.
- **count**: integer occurrences or severity-weighted count within the tracking window (per Part 8 / NEXUS agreement).

Also documented in `workspaces/builder/MEMORY.md` header comment.

## `openclaw.json` merge

Append `agents.list` entries from `part3-agents/openclaw-agent-entries.json` using `part3-agents/scripts/update-openclaw-config.sh` (backs up config, requires `jq`).

## Tests (expected on VM)

Not executed in this workspace session. After install, run the Part 3 prompt tests (`openclaw agents list`, per-agent chats, `stat …/SOUL.md` → `0444`).

## Local Validation

Output from `bash part3-agents/scripts/test-agents-local.sh` (repository root, Git Bash on Windows; JSON check used **Node** because `python3` was not on PATH):

```
=== Part 3 local validation (cwd: /c/Users/dell/desktop files/h1/FASG_agent) ===

--- Check 1: SOUL.md files exist and word count > 300 ---
  401 /c/Users/dell/desktop files/h1/FASG_agent/part3-agents/workspaces/builder/SOUL.md
  434 /c/Users/dell/desktop files/h1/FASG_agent/part3-agents/workspaces/coder/SOUL.md
  334 /c/Users/dell/desktop files/h1/FASG_agent/part3-agents/workspaces/keeper/SOUL.md
  414 /c/Users/dell/desktop files/h1/FASG_agent/part3-agents/workspaces/nexus/SOUL.md
  422 /c/Users/dell/desktop files/h1/FASG_agent/part3-agents/workspaces/researcher/SOUL.md
 2005 total
PASS: SOUL.md word count for builder: 401 (>300)
PASS: SOUL.md word count for coder: 434 (>300)
PASS: SOUL.md word count for keeper: 334 (>300)
PASS: SOUL.md word count for nexus: 414 (>300)
PASS: SOUL.md word count for researcher: 422 (>300)

--- Check 2: Required phrases in SOUL.md ---
PASS: grep 'NEVER run exec' → SOUL.md
PASS: grep 'NEVER use exec on the VM directly' → SOUL.md
PASS: grep 'NEVER writes files' → SOUL.md
PASS: grep 'NEVER run exec' → SOUL.md
PASS: grep 'NEVER push to main directly' → SOUL.md

--- Check 3: Skill files (>150 words each) ---
PASS: skills builder/deploy.md: 337 words
PASS: skills builder/self-grow.md: 308 words
PASS: skills coder/coding.md: 285 words
PASS: skills coder/debug.md: 230 words
PASS: skills coder/fim.md: 243 words
PASS: skills coder/testing.md: 243 words
PASS: skills keeper/compress.md: 230 words
PASS: skills keeper/memory.md: 227 words
PASS: skills nexus/doctor.md: 359 words
PASS: skills nexus/router.md: 373 words
PASS: skills nexus/telegram.md: 313 words
PASS: skills researcher/research.md: 231 words
PASS: skills researcher/summarize.md: 224 words
PASS: shared-skills/doctor.md: 359 words
PASS: shared-skills/router.md: 373 words
PASS: shared-skills/telegram.md: 313 words
PASS: skill file counts: 13 workspace + 3 shared = 16 total

--- Check 4: openclaw-agent-entries.json ---
PASS: JSON valid; agents.list has exactly 5 entries

--- Check 5: install-workspaces.sh chmod 444 ---
PASS: chmod 444 applied inside loop over 5 agents (single line; covers all SOUL.md)

=== RESULT: PASS (all checks) ===
```

Notes:

- JSON validation uses `python3` / `py -3` / `python` when available; otherwise **`jq`**, otherwise **`node`** (same order of attempt as in the script).
- `install-workspaces.sh` contains **one** `chmod 444` line inside a loop over all five agents; the script treats that as satisfying the “all five SOUL.md read-only” requirement (literal `grep -c` would be `1`, not `5`).

## Sub-agent spawn templates

| Sub-agent | Parent | Model | Provider | Tools Allow | Tools Deny |
|-----------|--------|-------|----------|-------------|------------|
| `pdf-analyst` | researcher | mistral-7b | snowflake | read, pdf_hf | exec, write, bash, sessions_spawn |
| `code-reviewer` | coder | codestral-latest | codestral_bypass | read | exec, write, bash, sessions_spawn |
| `deploy-validator` | builder | llama3.1-8b | snowflake | read, hf_api_poll | exec, write, bash, github_api, sessions_spawn |
| `media-analyst` | researcher | mistral-7b | snowflake | read, media_hf | exec, write, bash, sessions_spawn |
| `data-analyst` | nexus | llama3.3-70b | snowflake | read, embed_hf, neon_read, snowflake_search | exec, write, bash, sessions_spawn |

**SUB_AGENT_CONFIG**: `part3-agents/sub-agents/spawn-templates.json`

**STATUS**: 5 sub-agents defined with parent, model, tool allow/deny lists

**Spawn rules**:
- `maxSpawnDepth`: 2
- `maxChildrenPerAgent`: 5
- `maxConcurrent`: 8
- `loopDetection`: true

---

## Merge Scripts

MERGE_SCRIPT=part3-agents/scripts/merge-agent-config.sh

VALIDATE_SCRIPT=part3-agents/scripts/validate-merged-config.sh

STATUS=ready to run after VM provisioned and Part 1 router URL confirmed

**merge-agent-config.sh** — Merges `agents.list` from `part3-agents/openclaw-agent-entries.json` into a target `openclaw.json` (default `part2-vm/config/openclaw.json`). Backs up the target as `openclaw.json.bak.YYYYMMDD_HHMMSS`, writes merged JSON to a temp file, validates JSON, prints unified `diff` (backup vs merged), then replaces the target. Merge implementation order: **python3** → **py -3** → **python**, then **jq**, then **node**.

**validate-merged-config.sh** — After merge, checks `gateway.bind`, `tools.exec.ask`, five agent entries, agent ID set, `model.baseURL` placeholder (WARN only), and JSON parse. Order: **python** variants, then **jq**, then **node**. Exit code **1** if any line reports FAIL (WARN does not fail).

Example (from repo root, after editing `model.baseURL` on the VM when the router URL is known):

```bash
bash part3-agents/scripts/merge-agent-config.sh part2-vm/config/openclaw.json
bash part3-agents/scripts/validate-merged-config.sh part2-vm/config/openclaw.json
```

## Assumptions

- Tool names in `tools.allow` / `tools.deny` match gateway plugin registrations for HF workers (`browser_hf`, `embed_hf`, `pdf_hf`, `code_sandbox_hf`, etc.).
- `anthropic/claude-sonnet-4-6` is the Gradient/Claude Sonnet 4.6 stand-in in the model catalog; actual routing uses Part 1 router + Part 2 gateway.
- Official URL `https://docs.openclaw.ai/concepts/soul` returned 404 at fetch time; SOUL structure follows [Agent workspace](https://docs.openclaw.ai/concepts/agent-workspace.md) bootstrap file map and Part 3 mandatory phrases.

## Known gaps / follow-ups

- Validate `jq` merge against a real `openclaw.json` (schema may require additional keys).
- Confirm exact provider model ids for Snowflake/Codestral/Fireworks against your live catalog (`openclaw models`).
