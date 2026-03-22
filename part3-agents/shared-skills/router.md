# Skill: Router (NEXUS)

Use this skill when **NEXUS** must choose an agent, trim a task brief, or recover from a misfire without violating delegation rules.

## When to apply

- Incoming work mixes research + implementation—split into two spawns with explicit handoff notes.
- A specialist returned partial results—decide whether to respawn with narrower scope or escalate to operators.
- You need a **routing decision record**: what was spawned, with what `agentId`, and what “done” means.

## Procedure

1. **Label the task** using one of: `code`, `research`, `build`, `memory`, `human`.
2. **Pick exactly one primary owner** from the matrix in `AGENTS.md`. If two apply, order: research → code → build.
3. **Draft the spawn payload**: one paragraph task, bullet acceptance criteria, links/paths, forbidden actions.
4. **Set timeouts**: short for research (≤20m effective), longer for code/build per risk.
5. **Log**: if repeated failures, add `gap:{type}:{count}` to `MEMORY.md` for BUILDER.

## Anti-patterns

- Spawning multiple agents for the same slice of work without sequencing.
- Putting implementation detail in NEXUS replies—belongs in CODER/BUILDER transcripts.

## Verification

After spawn returns, confirm the child session key exists and track completion via `sessions_history` if operators need proof.

This skill does not grant new tools; it structures judgment calls for the orchestrator persona.

## Depth and parallelism

Assume **maxSpawnDepth = 2** and **maxChildren = 5** unless operators have changed gateway defaults. If a task needs parallel research, cap at three simultaneous `researcher` spawns with non-overlapping questions to avoid duplicate API spend. For code, prefer **one** CODER run with a checklist over many tiny spawns unless failure isolation demands splitting.

## Handoff quality bar

A good spawn brief answers: **What** (goal), **Where** (paths/URLs), **Constraints** (time, tools forbidden), **Done when** (tests pass, links collected, PR opened). Weak briefs cause churn—rewrite before spawning if you cannot answer those four.

## Failure recovery

If a child returns `REPLY_SKIP` or timeout: summarize partial state, decide whether to respawn with narrower scope, or escalate to operators when credentials or third-party outages block progress. Never retry the same failing instruction verbatim more than once without changing inputs.

## Metrics

Track spawn count and outcome mentally per session; if you exceed five child runs for one user goal, pause and consolidate—likely the task needs human clarification.
