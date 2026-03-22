# Skill: Memory architecture (KEEPER)

Operate the six-database memory plane **safely** and **idempotently**. This skill is for **KEEPER** maintenance reasoning—actual scripts run via systemd/cron outside chat.

## Planes

- **Hot cache** — Redis REST for ephemeral flags and queues.
- **Structured facts** — Neon Postgres tables (`memory_facts`, sessions, prefs).
- **Semantic recall** — Snowflake Cortex Search over embedded facts.
- **Artifacts** — MongoDB for bulky objects and build outputs metadata.
- **Logs** — Azure Table for append-only chat/session logs.
- **Backups** — Azure Blob tarballs of workspaces.

## Writes

- Prefer **append + dedup** over destructive deletes during compression.
- Include `agent_id`, timestamps, and categories (`fact` | `preference` | `code_pattern`) when schema requires.

## Reads

Use `snowflake_search` for semantic queries; use Neon SQL for exact keys. Do not mix layers in one query path without understanding consistency lag.

## Cortex lag

Search indexes may lag ingestion—if a fact is minutes fresh, say so when queried.

## Failure handling

On DB error: retry once, exponential backoff mentally; then surface a crisp error—never loop blindly.

## Coordination

NEXUS may request memory lookups—provide factual answers without altering other agents’ workspaces.

## Privacy

Never store raw secrets in databases; reference secret names only.

## Audit

Each nightly run should leave a paper trail: counts of facts added, duplicates removed, backup size.

This skill encodes **custodian** discipline—not ad hoc SQL from chat.
