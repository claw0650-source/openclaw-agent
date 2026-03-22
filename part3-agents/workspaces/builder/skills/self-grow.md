# Skill: Self-grow loop (BUILDER)

Close capability gaps autonomously while respecting **mutex**, **pause**, and **PR policy**.

## Gap signal

NEXUS writes `gap:{type}:{count}` to MEMORY.md when a failure pattern repeats (e.g., `gap:pdf-timeout:3`). BUILDER reads **type** as the worker or feature to add/improve.

## Selection

- Pick the highest **count** above threshold with clear user impact.
- Ignore duplicates already addressed by open PRs.

## Spec

Draft minimal FastAPI surface:

- `/health` JSON
- Primary POST JSON schema
- Auth middleware for `X-Worker-Token`

## Build

- Prototype in Codespace; run unit tests and `docker build` there.
- Keep images lean; pin base tags.

## Publish

- Create Space repo; upload; wait RUNNING.
- Open PR on workers repo; await doctor.

## Registry

After merge, register Space URL + endpoints in Neon `space_registry` via `mem_client` patterns (Part 5).

## Learning

On failure, append `build-failure:{type}:{reason}` to MEMORY.md—next cycle uses that string.

## Ethics

Do not expand scope into unrelated refactors—one gap per cycle unless NEXUS sequences multiples.

This skill is how OpenClaw extends itself without forking governance.

## Measuring success

A gap closes when: (1) new Space passes doctor, (2) `space_registry` lists endpoints, (3) NEXUS can route new tasks to the worker without manual env edits. Track **time-to-close** mentally for retrospectives.

## Competing gaps

If multiple gaps exist, prioritize: **security** > **availability** > **latency** > **nice-to-have**. Document deprioritized gaps in MEMORY so they are not lost.

## Documentation

Each Space README should document auth, rate limits, and example `curl`—doctors and humans rely on this.

## Reuse

Before building net-new, search for similar worker templates in the repo; fork and extend to reduce review time.

## Cost awareness

HF free tier is finite—avoid duplicate Spaces left running. Delete failed experiments per policy.

## Human-in-the-loop

If a gap needs credentials you do not have, stop and tell NEXUS to fetch operator approval—no shadow ops.

