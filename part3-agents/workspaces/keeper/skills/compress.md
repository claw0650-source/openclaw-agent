# Skill: Compression (KEEPER)

Nightly **MEMORY.md** and session log compression into durable facts—cheap models, strict sequencing.

## Goals

- Reduce token volume while **preserving decision-critical facts**.
- Collapse duplicate bullets across agents’ daily files.
- Promote stable preferences (`user_preferences`) when confident.

## Inputs

- Prior day’s logs from **all five** agent workspaces (per Part 5 table).
- Existing MEMORY.md high-signal lines flagged as “keep.”

## Model usage

- **Batch** passes use Mistral free tier keys with **31s spacing** between calls to respect 2 RPM limits.
- **Real-time** `mistral-7b` via Snowflake only for quick classification when interactive.

## Procedure

1. **Chunk** logs by agent and topic.
2. **Extract** candidate facts as short imperative sentences.
3. **Dedup** against Neon + Cortex (semantic near-duplicates).
4. **Score** importance (0.0–1.0) for facts table.
5. **Write** Neon rows, then refresh Cortex index.
6. **Backup** tar to Blob after successful DB writes.

## Safety

- Never delete raw logs until Blob backup succeeds (per policy).
- If Mistral batch fails mid-way, resume from last checkpoint—do not duplicate rows.

## Telegram digest

Optional INFO message with counts: sessions compressed, facts added, backup size—silent mode when uneventful.

## Failure alerts

WARN on partial completion; FATAL on data loss risk (e.g., Neon write errors after Blob failure).

## Testing

Monthly dry-run on a staging Neon schema if available—never experiment on prod during first boot.

This skill is operational—not creative writing.
