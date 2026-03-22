# OpenClaw Memory Stack (Part 5)

6-layer memory architecture for the OpenClaw autonomous agent system.

## Architecture Overview

| Layer | Technology | Purpose | Latency |
|-------|------------|---------|---------|
| Hot Cache | Upstash Redis | Session state, tool call queue | <5ms |
| Short-term | Neon Postgres | memory_facts, session_history, user_preferences | 1-5ms |
| Semantic Search | Snowflake Cortex Search | Vector search over facts | ~100ms |
| Artifacts | MongoDB Atlas M0 | Build outputs, deploy history | ~50ms |
| Session Logs | Azure Table Storage | Append-only chat logs | ~10ms |
| Backups | Azure Blob Storage | Workspace tar.gz backups | ~500ms |

## Directory Structure

```
part5-memory/
├── db/
│   ├── neon_schema.sql          # Neon Postgres CREATE TABLE statements
│   ├── mongodb_schema.py        # MongoDB collection + index creation
│   ├── snowflake_setup.sql      # Snowflake table + Cortex Search Service
│   └── test_all_connections.py  # Test all 6 DB connections
├── src/
│   └── mem_client.py            # Unified Python client (also in shared/)
├── scripts/
│   ├── keeper_cron.py           # KEEPER 2am compression job
│   ├── keeper_cron.service      # systemd service file
│   ├── keeper_cron.timer        # systemd timer (OnCalendar=02:00)
│   ├── backup.sh                # Workspace backup to Azure Blob
│   └── install-memory.sh        # Installation script
└── README.md
```

## Environment Variables

All credentials from environment variables (never hardcoded):

```bash
# Upstash Redis
REDIS_REST_URL=https://xxx.upstash.io
REDIS_REST_TOKEN=xxx

# Neon Postgres (Azure East US 2)
NEON_DATABASE_URL=postgresql://user:pass@ep-xxx.eastus2.azure.neon.tech/openclaw

# Snowflake (Azure East US 2)
SF_ACCOUNT=your-account.eastus2.azure
SF_PAT=your_programmatic_access_token

# MongoDB Atlas
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/openclaw

# Azure Storage (Table + Blob)
AZURE_STORAGE_CONNECTION_STRING=DefaultEndpointsProtocol=https;...

# Mistral API (KEEPER compression)
MISTRAL_KEY_1=xxx
MISTRAL_KEY_2=xxx

# Telegram (daily digest)
BOT_TOKEN=xxx
CHAT_ID=xxx
```

## Installation

```bash
# Run installation script
cd part5-memory/scripts
sudo ./install-memory.sh

# Edit environment file
sudo nano /etc/openclaw-memory.env

# Test all connections
python3 /opt/openclaw/part5-memory/db/test_all_connections.py
```

## Usage

### mem_client.py

```python
from part5-memory.src.mem_client import MemClient
# Or from shared.mem_client import MemClient

client = MemClient()

# Snowflake Cortex Search
results = client.search_memory("Python best practices", limit=5)

# Neon Postgres - write fact
fact_id = client.write_fact("Always use context managers", "code_pattern", "coder")

# Neon Postgres - get session
session = client.get_session("session-123")

# Azure Table - append session log
client.append_session("nexus", "session-123", "user", "Hello", 10)

# Upstash Redis - cache
client.cache_set("key", "value", ttl_seconds=3600)
value = client.cache_get("key")

# MongoDB - artifacts
client.save_artifact("llm-worker", "https://...", {"type": "space"})
artifact = client.get_artifact("llm-worker")

# Neon - space registry
client.register_space("llm-worker", "https://...", "WORKER_SECRET", {"/health": "GET"})
registry = client.get_space_registry()

# Health check
health = client.health_check()
```

### KEEPER Cron

The KEEPER job runs daily at 2am via systemd timer:

```bash
# Check timer status
systemctl status keeper-cron.timer

# View next run time
systemctl list-timers | grep keeper

# Manual dry-run
python3 /opt/openclaw/part5-memory/scripts/keeper_cron.py --dry-run

# Manual execution
sudo systemctl start keeper-cron.service

# View logs
journalctl -u keeper-cron.service -f
```

### Backup Script

```bash
# Test backup (no upload)
./backup.sh --test

# Full backup
./backup.sh
```

## KEEPER Cron Timeline

| Time | Task | Model |
|------|------|-------|
| 02:00 | Load memory logs from all workspaces | — |
| 02:05 | Compress to facts (Mistral key 1) | mistral-nemo-latest |
| 02:36 | Sleep 31s (rate limit) | — |
| 02:40 | Dedup vs existing (Mistral key 2) | mistral-nemo-latest |
| 03:11 | Sleep 31s (rate limit) | — |
| 03:15 | Write facts to Neon Postgres | — |
| 03:20 | Rebuild Snowflake Cortex Search index | — |
| 03:30 | Backup workspaces to Azure Blob | — |
| 03:35 | Send daily digest to Telegram | — |

## Database Schemas

### Neon Postgres

- `memory_facts`: id, content, category, agent_id, created_at, importance_score
- `session_history`: id, agent_id, session_id, role, content, tokens, created_at
- `user_preferences`: key, value, updated_at
- `deploy_history`: id, space_name, space_url, pr_number, status, created_at, validated_at
- `space_registry`: space_name (PK), space_url, worker_secret_ref, health_last_ok, endpoints_json

### Snowflake Cortex Search

Service name: `openclaw_memory`
Warehouse: `openclaw_wh` (XSMALL)
TARGET_LAG: `1 hour`

## Testing

```bash
# Test all connections
python3 db/test_all_connections.py

# Test mem_client methods
python3 -c "
from part5-memory.src.mem_client import MemClient
m = MemClient()
m.write_fact('test', 'preference', 'nexus')
print(m.search_memory('test'))
"

# Test cache
python3 -c "
from part5-memory.src.mem_client import MemClient
m = MemClient()
m.cache_set('k', 'v', 60)
print(m.cache_get('k'))
"
```

## Region Requirements

All databases MUST be in **Azure East US 2** region for low latency from the Azure VM:

- ✅ Neon Postgres: Select Azure East US 2 during project creation
- ✅ Snowflake: Account must be `xxx.eastus2.azure` (not `eastus`)
- ✅ Azure Storage: East US 2 region
- ⚠️ MongoDB Atlas: Choose closest region (East US)
- ⚠️ Upstash Redis: Global edge network (auto-selects closest)

## Build Report

See `build-reports/part5-memory.md` for deployment details.
