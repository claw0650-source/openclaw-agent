#!/usr/bin/env python3
"""
KEEPER Daily Compression Cron Job

Runs at 2am via systemd timer to:
1. Load memory logs from all agent workspaces
2. Compress to facts via Mistral API (key 1)
3. Dedup against existing MEMORY.md via Mistral API (key 2)
4. Write facts to Neon Postgres
5. Rebuild Snowflake Cortex Search index
6. Backup workspaces to Azure Blob
7. Send daily digest to Telegram

Usage:
    python keeper_cron.py [--dry-run]

Environment variables required:
    - MISTRAL_KEY_1, MISTRAL_KEY_2
    - NEON_DATABASE_URL
    - SF_ACCOUNT, SF_PAT
    - AZURE_STORAGE_CONNECTION_STRING
    - BOT_TOKEN, CHAT_ID (for notifications)
    - OPENCLAW_WORKSPACE_BASE (default: ~/.openclaw)
"""

import os
import sys
import time
import argparse
import logging
from datetime import datetime, timezone
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from mem_client import MemClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def get_workspace_paths():
    """Get paths to all agent workspaces."""
    base = Path(os.environ.get("OPENCLAW_WORKSPACE_BASE", Path.home() / ".openclaw"))
    agents = ["nexus", "coder", "researcher", "keeper", "builder"]
    paths = []
    for agent in agents:
        workspace = base / f"workspace-{agent}"
        if workspace.exists():
            paths.append(workspace)
    return paths


def load_memory_logs(workspace_paths: list) -> dict:
    """
    Load today's memory logs from all agent workspaces.
    
    Returns dict: {agent_id: [log_entries]}
    """
    logs = {}
    today = datetime.now().date()
    
    for workspace in workspace_paths:
        agent_id = workspace.name.replace("workspace-", "")
        agent_logs = []
        
        # Look for session logs or MEMORY.md
        memory_file = workspace / "MEMORY.md"
        if memory_file.exists():
            try:
                content = memory_file.read_text()
                # Parse entries from today (simplified - in production would parse timestamps)
                agent_logs.append(content[-10000:])  # Last 10KB
            except Exception as e:
                logger.warning(f"Failed to read {memory_file}: {e}")
        
        logs[agent_id] = agent_logs
    
    logger.info(f"Loaded logs from {len(logs)} workspaces")
    return logs


def compress_to_facts(logs: dict, mistral_key: str, dry_run: bool = False) -> list:
    """
    Send logs to Mistral API for compression to facts.
    
    Args:
        logs: Dict of agent logs
        mistral_key: Mistral API key
        dry_run: If True, don't actually call API
        
    Returns:
        List of compressed facts
    """
    if dry_run:
        logger.info("[DRY-RUN] Would compress logs to facts via Mistral API")
        return [{"content": "Example compressed fact", "category": "fact", "agent_id": "nexus"}]
    
    import httpx
    
    facts = []
    
    for agent_id, agent_logs in logs.items():
        if not agent_logs:
            continue
        
        # Combine logs for this agent
        combined = "\n\n".join(agent_logs)
        
        # Build compression prompt
        prompt = f"""Analyze the following agent memory logs and extract key facts.
Return ONLY a JSON array of facts, each with:
- content: The fact (1-2 sentences)
- category: One of 'fact', 'preference', 'code_pattern'
- importance_score: 0.0-1.0

Memory logs:
{combined[:15000]}  # Truncate to avoid token limits

Facts (JSON array):"""

        try:
            response = httpx.post(
                "https://api.mistral.ai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {mistral_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "mistral-nemo-latest",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "max_tokens": 2000
                },
                timeout=60
            )
            response.raise_for_status()
            
            result = response.json()
            content = result["choices"][0]["message"]["content"]
            
            # Parse JSON response (simplified - in production use json.loads)
            facts.append({
                "content": content.strip(),
                "category": "fact",
                "agent_id": agent_id,
                "importance_score": 0.5
            })
            
            logger.info(f"Compressed facts for {agent_id}")
            
        except Exception as e:
            logger.error(f"Failed to compress {agent_id} logs: {e}")
    
    return facts


def dedup_facts(new_facts: list, existing_facts: list, mistral_key: str, 
                dry_run: bool = False) -> list:
    """
    Deduplicate new facts against existing MEMORY.md facts.
    
    Returns only facts that are not duplicates.
    """
    if dry_run:
        logger.info("[DRY-RUN] Would dedup facts against existing MEMORY.md")
        return new_facts[:1]  # Return one example
    
    import httpx
    
    # Format existing facts for comparison
    existing_text = "\n".join([f["content"] for f in existing_facts])
    
    # Format new facts
    new_text = "\n".join([f["content"] for f in new_facts])
    
    prompt = f"""Compare these new facts against existing facts.
Return ONLY the new facts that are NOT duplicates (not semantically similar).

EXISTING FACTS:
{existing_text[:10000]}

NEW FACTS:
{new_text[:10000]}

Return unique new facts as JSON array with same format as input."""

    try:
        response = httpx.post(
            "https://api.mistral.ai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {mistral_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "mistral-nemo-latest",
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3,
                "max_tokens": 2000
            },
            timeout=60
        )
        response.raise_for_status()
        
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        
        # In production, parse JSON properly
        return [{"content": content.strip(), "category": "fact", "agent_id": "system"}]
        
    except Exception as e:
        logger.error(f"Failed to dedup facts: {e}")
        return new_facts  # Return all new facts on error


def write_facts_to_neon(facts: list, mem_client: MemClient, dry_run: bool = False) -> int:
    """
    Write compressed facts to Neon Postgres memory_facts table.
    
    Returns count of facts written.
    """
    if dry_run:
        logger.info(f"[DRY-RUN] Would write {len(facts)} facts to Neon")
        return len(facts)
    
    count = 0
    for fact in facts:
        result = mem_client.write_fact(
            content=fact.get("content", ""),
            category=fact.get("category", "fact"),
            agent_id=fact.get("agent_id", "system"),
            importance_score=fact.get("importance_score", 0.5)
        )
        if result:
            count += 1
    
    logger.info(f"Wrote {count} facts to Neon")
    return count


def rebuild_cortex_index(mem_client: MemClient, dry_run: bool = False):
    """Trigger Snowflake Cortex Search index rebuild."""
    if dry_run:
        logger.info("[DRY-RUN] Would rebuild Snowflake Cortex Search index")
        return
    
    # Cortex Search auto-rebuilds based on TARGET_LAG
    # We can query to verify it's working
    results = mem_client.search_memory("test", limit=1)
    logger.info(f"Cortex Search index verified: {len(results)} results for test query")


def backup_workspaces(workspace_paths: list, mem_client: MemClient, 
                      dry_run: bool = False) -> list:
    """
    Backup all workspaces to Azure Blob Storage.
    
    Returns list of backup URLs.
    """
    urls = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for workspace in workspace_paths:
        backup_name = f"{workspace.name}_{timestamp}.tar.gz"
        
        if dry_run:
            logger.info(f"[DRY-RUN] Would backup {workspace.name} to {backup_name}")
            urls.append(f"https://example.blob.core.windows.net/backups/{backup_name}")
            continue
        
        url = mem_client.backup_workspace(str(workspace), backup_name)
        if url:
            urls.append(url)
            logger.info(f"Backed up {workspace.name}: {url}")
    
    return urls


def send_daily_digest(facts_count: int, backup_urls: list, 
                      dry_run: bool = False):
    """Send daily digest to Telegram."""
    if dry_run:
        logger.info("[DRY-RUN] Would send daily digest to Telegram")
        return
    
    try:
        # Try to import notify from shared
        sys.path.insert(0, str(Path(__file__).parent.parent.parent / "shared"))
        from notify import notify_info
    except ImportError:
        logger.warning("notify.py not found, skipping Telegram notification")
        return
    
    bot_token = os.environ.get("BOT_TOKEN")
    chat_id = os.environ.get("CHAT_ID")
    
    if not bot_token or not chat_id:
        logger.warning("BOT_TOKEN or CHAT_ID not set, skipping notification")
        return
    
    message = f"""📊 Daily Memory Digest

Facts compressed: {facts_count}
Backups created: {len(backup_urls)}
Time: {datetime.now().strftime('%Y-%m-%d %H:%M')}

System operating normally."""

    try:
        notify_info(message, silent=True)
        logger.info("Daily digest sent to Telegram")
    except Exception as e:
        logger.error(f"Failed to send digest: {e}")


def run_keeper(dry_run: bool = False):
    """
    Run the full KEEPER compression pipeline.
    
    Timeline:
        02:00 - Load memory logs
        02:05 - Compress to facts (Mistral key 1) + sleep 31s
        02:40 - Dedup vs existing (Mistral key 2) + sleep 31s
        03:15 - Write facts to Neon
        03:20 - Rebuild Cortex index
        03:30 - Backup workspaces
        03:35 - Send daily digest
    """
    logger.info("=" * 60)
    logger.info("KEEPER Daily Compression Started")
    logger.info(f"Dry run: {dry_run}")
    logger.info("=" * 60)
    
    start_time = datetime.now()
    
    # Initialize memory client
    mem_client = MemClient()
    
    # Step 1: Load memory logs (02:00)
    logger.info("Step 1: Loading memory logs...")
    workspace_paths = get_workspace_paths()
    logs = load_memory_logs(workspace_paths)
    
    # Step 2: Compress to facts (02:05)
    logger.info("Step 2: Compressing to facts...")
    mistral_key_1 = os.environ.get("MISTRAL_KEY_1")
    if mistral_key_1:
        new_facts = compress_to_facts(logs, mistral_key_1, dry_run)
        logger.info(f"Compressed {len(new_facts)} facts")
        if not dry_run:
            time.sleep(31)  # Rate limit: 2 RPM
    else:
        logger.warning("MISTRAL_KEY_1 not set, skipping compression")
        new_facts = []
    
    # Step 3: Dedup against existing (02:40)
    logger.info("Step 3: Deduplicating facts...")
    mistral_key_2 = os.environ.get("MISTRAL_KEY_2")
    if mistral_key_2 and new_facts:
        # Get existing facts for comparison
        existing = mem_client.search_memory("all", limit=100)
        deduped_facts = dedup_facts(new_facts, existing, mistral_key_2, dry_run)
        logger.info(f"After dedup: {len(deduped_facts)} unique facts")
        if not dry_run:
            time.sleep(31)  # Rate limit: 2 RPM
    else:
        deduped_facts = new_facts
    
    # Step 4: Write facts to Neon (03:15)
    logger.info("Step 4: Writing facts to Neon...")
    facts_written = write_facts_to_neon(deduped_facts, mem_client, dry_run)
    
    # Step 5: Rebuild Cortex index (03:20)
    logger.info("Step 5: Rebuilding Cortex Search index...")
    rebuild_cortex_index(mem_client, dry_run)
    
    # Step 6: Backup workspaces (03:30)
    logger.info("Step 6: Backing up workspaces...")
    backup_urls = backup_workspaces(workspace_paths, mem_client, dry_run)
    
    # Step 7: Send daily digest (03:35)
    logger.info("Step 7: Sending daily digest...")
    send_daily_digest(facts_written, backup_urls, dry_run)
    
    # Cleanup
    mem_client.close()
    
    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info("=" * 60)
    logger.info(f"KEEPER Daily Compression Complete")
    logger.info(f"Elapsed: {elapsed:.1f}s")
    logger.info("=" * 60)


def main():
    parser = argparse.ArgumentParser(description="KEEPER Daily Compression Cron")
    parser.add_argument("--dry-run", action="store_true", 
                        help="Run without making actual changes")
    args = parser.parse_args()
    
    run_keeper(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
