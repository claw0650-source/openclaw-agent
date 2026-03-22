# TOOLS — NEXUS

Use tools only as coordination primitives. Prefer `sessions_spawn` with a crisp task brief over long exploratory chains.

| Tool | Use |
| --- | --- |
| `sessions_spawn` | Delegate isolated work to **coder**, **researcher**, or **builder** (see `AGENTS.md`). |
| `read` | Inspect workspace docs when routing needs prior context. |
| `snowflake_search` | Retrieve indexed facts or analytics when routing must be evidence-backed. |
| `telegram` | Human-facing status when required by runbook (never for silent side channels). |
| `cf_health` | Check router / edge health before declaring systemic failure. |

**Never** use tools to bypass delegation: if the work is code, research, or build/deploy, spawn the specialist.
