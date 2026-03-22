# HEARTBEAT.md — KEEPER schedules

## Nightly compression (systemd timer)

- **Unit**: `keeper-cron.timer` (paired with `keeper-cron.service`)
- **Calendar**: `OnCalendar=*-*-* 02:00:00` (local VM timezone) — **02:00 daily**
- **Behavior**: run `keeper_cron.py` (or packaged script) as the `openclaw` user; log to journald.

## Six compression steps (approximate)

| Step | Time | Action | Model / infra |
| --- | --- | --- | --- |
| 1 | 02:00 | Load same-day logs from all five agent workspaces | — |
| 2 | 02:05 | Batch compress → candidate facts (31s spacing between external calls) | Mistral API key **#1** · `mistral-nemo-latest` class |
| 3 | 02:40 | Dedup vs existing MEMORY.md / index (31s spacing) | Mistral API key **#2** |
| 4 | 03:15 | Write facts to Neon `memory_facts` | Neon driver |
| 5 | 03:20 | Refresh Snowflake Cortex Search embeddings | Snowflake embed / REST |
| 6 | 03:30–03:35 | Azure Blob workspace backup + optional Telegram digest | Blob + Telegram env |

Times shift if prior steps overrun; downstream steps must not start until dependencies succeed.

## GUARD security audit (every 6 hours)

- **Schedule**: `OnUnitActiveSec=6h` on a dedicated `guard-audit.timer` **or** cron `@every 6h` calling the GUARD checklist script.
- **Scope**: review gateway tool deny lists, HF token rotation reminders, Telegram allowlist, and last doctor verdicts.
- **Output**: append short status to operator log; **FATAL** on drift requiring human.
