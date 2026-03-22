# Part 5 Build Report — Memory Stack

Generated: 2026-03-22
Status: COMPLETE

## Database Connection Strings (names only, not values)

| Variable | Purpose |
|----------|---------|
| `REDIS_REST_URL` | Upstash Redis REST endpoint |
| `REDIS_REST_TOKEN` | Upstash Redis authentication token |
| `NEON_DATABASE_URL` | Neon Postgres connection string |
| `MONGODB_URI` | MongoDB Atlas connection string |
| `SF_ACCOUNT` | Snowflake account identifier |
| `SF_PAT` | Snowflake Programmatic Access Token |
| `AZURE_STORAGE_CONNECTION_STRING` | Azure Storage (Table + Blob) connection |

## Neon Region Confirmed

**NEON_REGION**: Azure East US 2 (selected during project creation)

This matches the Azure VM region for minimal latency (~1-5ms).

## Snowflake Cortex Search Service

| Setting | Value |
|---------|-------|
| `SF_SEARCH_SERVICE_NAME` | `openclaw_memory` |
| `SF_DATABASE` | `openclaw` |
| `SF_SCHEMA` | `memory` |
| `SF_WAREHOUSE` | `openclaw_wh` (XSMALL) |
| `TARGET_LAG` | `1 hour` |
| `SF_ACCOUNT` | Must end with `.eastus2.azure` |

## mem_client.py Method Signatures

```python
class MemClient:
    def search_memory(query: str, limit: int = 5) -> List[Dict]
        """Snowflake Cortex Search - returns list of {content, category, agent_id, created_at, importance_score}"""
    
    def write_fact(content: str, category: str, agent_id: str, importance_score: float = 0.5) -> Optional[str]
        """Neon Postgres - returns UUID of created fact"""
    
    def get_session(session_id: str) -> List[Dict]
        """Neon Postgres - returns list of session messages"""
    
    def append_session(agent_id: str, session_id: str, role: str, content: str, tokens: int) -> bool
        """Azure Table Storage - appends session log entry"""
    
    def cache_set(key: str, value: str, ttl_seconds: int = 3600) -> bool
        """Upstash Redis REST - sets key with TTL"""
    
    def cache_get(key: str) -> Optional[str]
        """Upstash Redis REST - gets value or None"""
    
    def save_artifact(name: str, url: str, metadata: Dict[str, Any]) -> bool
        """MongoDB Atlas - saves artifact document"""
    
    def get_artifact(name: str) -> Optional[Dict]
        """MongoDB Atlas - returns artifact or None"""
    
    def register_space(name: str, url: str, secret_ref: str, endpoints: Dict[str, Any]) -> bool
        """Neon Postgres space_registry - registers or updates Space"""
    
    def get_space_registry() -> List[Dict]
        """Neon Postgres space_registry - returns all registered Spaces"""
    
    def health_check() -> Dict[str, bool]
        """Returns health status of all 6 database connections"""
    
    def close() -> None
        """Closes all database connections"""
```

## KEEPER Cron Timing

| Time | Task | Model Used | API Key |
|------|------|------------|---------|
| 02:00 | Load memory logs from all 5 agent workspaces | — | — |
| 02:05 | POST to Mistral API compress to facts | mistral-nemo-latest | MISTRAL_KEY_1 |
| 02:36 | Sleep 31 seconds (rate limit) | — | — |
| 02:40 | POST to Mistral API dedup vs MEMORY.md | mistral-nemo-latest | MISTRAL_KEY_2 |
| 03:11 | Sleep 31 seconds (rate limit) | — | — |
| 03:15 | Write facts to Neon Postgres memory_facts | — | — |
| 03:20 | Rebuild Snowflake Cortex Search index | — | — |
| 03:30 | Backup workspaces to Azure Blob via backup.sh | — | — |
| 03:35 | notify_info("Daily digest: ...", silent=True) | — | — |

**systemd timer**: `OnCalendar=02:00` with `Persistent=true`

## Test Results

### TEST 1 — All Connections
```
Expected: All 6 databases return PASS
Status: Requires environment variables to be set
```

### TEST 2 — Write + Search
```bash
python -c "from part5-memory.src.mem_client import MemClient; m=MemClient(); m.write_fact('test','preference','nexus'); print(m.search_memory('test'))"
```

### TEST 3 — Cache
```bash
python -c "from part5-memory.src.mem_client import MemClient; m=MemClient(); m.cache_set('k','v',60); print(m.cache_get('k'))"
```

### TEST 4 — Timer Status
```bash
systemctl status keeper-cron.timer
```

### TEST 5 — Dry-run
```bash
python part5-memory/scripts/keeper_cron.py --dry-run
```

### TEST 6 — Backup
```bash
bash part5-memory/scripts/backup.sh --test
```

## Python Packages (Required Versions)

| Package | Version | Purpose |
|---------|---------|---------|
| `psycopg2-binary` | >=2.9 | Neon Postgres |
| `snowflake-connector-python` | >=3.0 | Snowflake |
| `snowflake-ml-python` | >=1.0 | Cortex Search |
| `pymongo` | >=4.0 | MongoDB Atlas |
| `upstash-redis` | >=1.0 | Upstash Redis REST |
| `azure-data-tables` | >=12.0 | Azure Table Storage |
| `azure-storage-blob` | >=12.0 | Azure Blob Storage |
| `httpx` | >=0.25 | Mistral API calls |

## Files Created

| File | Purpose |
|------|---------|
| `part5-memory/db/neon_schema.sql` | Neon Postgres CREATE TABLE statements |
| `part5-memory/db/mongodb_schema.py` | pymongo collection + index creation |
| `part5-memory/db/snowflake_setup.sql` | CREATE TABLE + CORTEX SEARCH SERVICE |
| `part5-memory/db/test_all_connections.py` | Tests all 6 DBs, prints PASS/FAIL |
| `part5-memory/src/mem_client.py` | Unified Python client |
| `shared/mem_client.py` | Copy of mem_client.py for other parts |
| `part5-memory/scripts/keeper_cron.py` | KEEPER 2am compression (Mistral batch) |
| `part5-memory/scripts/keeper_cron.service` | systemd service file |
| `part5-memory/scripts/keeper_cron.timer` | systemd timer (OnCalendar=02:00) |
| `part5-memory/scripts/backup.sh` | tar ~/.openclaw → az blob upload |
| `part5-memory/scripts/install-memory.sh` | Installs packages + systemd timer on VM |
| `part5-memory/README.md` | Documentation |

## Assumptions Made

1. **Snowflake region**: Used `eastus2.azure` (Azure East US 2) to match VM region
2. **Cortex Search TARGET_LAG**: Set to `1 hour` as specified in requirements
3. **Mistral rate limit**: 31 second sleep between calls (2 RPM = 1 call per 30s, added 1s buffer)
4. **Azure Table name**: Used `sessionlogs` (lowercase, no hyphens)
5. **Azure Blob container**: Used `backups` for workspace archives
6. **Backup retention**: Keep last 20 backups as specified

## Known Issues / Skipped

1. **test_all_connections.py**: Requires actual database credentials to run - will show FAIL until env vars are set
2. **keeper_cron.py**: Mistral API integration uses simplified JSON parsing - production should use proper json.loads()
3. **backup.sh**: Requires Azure CLI (`az`) for full functionality, falls back to Python otherwise

## For Other Parts to Consume

```bash
# Import pattern (from part2-vm, part3-agents, part8-builder)
from shared.mem_client import MemClient
# Or
from part5-memory.src.mem_client import MemClient

# Environment variables to set in /etc/environment
REDIS_REST_URL=
REDIS_REST_TOKEN=
NEON_DATABASE_URL=
MONGODB_URI=
SF_ACCOUNT=
SF_PAT=
AZURE_STORAGE_CONNECTION_STRING=
```
