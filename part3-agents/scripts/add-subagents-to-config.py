#!/usr/bin/env python3
"""
Add sub-agent configs to openclaw.json

Reads spawn-templates.json and merges subAgents into openclaw.json.
Also adds spawn_rules to gateway section.

Usage: python add-subagents-to-config.py [path_to_openclaw.json]

If no path provided, uses part2-vm/config/openclaw.json
"""

import json
import sys
import shutil
from datetime import datetime
from pathlib import Path


def main():
    # Determine paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    
    # Get openclaw.json path from argument or default
    if len(sys.argv) > 1:
        openclaw_path = Path(sys.argv[1])
    else:
        openclaw_path = project_root / "part2-vm" / "config" / "openclaw.json"
    
    spawn_templates_path = script_dir.parent / "sub-agents" / "spawn-templates.json"
    
    print("=" * 60)
    print("Add Sub-Agents to openclaw.json")
    print("=" * 60)
    print()
    
    # Check files exist
    if not openclaw_path.exists():
        print(f"ERROR: openclaw.json not found at {openclaw_path}")
        return 1
    
    if not spawn_templates_path.exists():
        print(f"ERROR: spawn-templates.json not found at {spawn_templates_path}")
        return 1
    
    # Load spawn-templates.json
    with open(spawn_templates_path, 'r') as f:
        spawn_data = json.load(f)
    
    sub_agents = spawn_data.get("sub_agents", [])
    spawn_rules = spawn_data.get("spawn_rules", {})
    
    print(f"Loaded {len(sub_agents)} sub-agents from spawn-templates.json")
    print(f"Sub-agents: {[a['id'] for a in sub_agents]}")
    print()
    
    # Load existing openclaw.json
    with open(openclaw_path, 'r') as f:
        config = json.load(f)
    
    # Create backup
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = openclaw_path.with_suffix(f".json.bak.{timestamp}")
    shutil.copy2(openclaw_path, backup_path)
    print(f"Created backup: {backup_path}")
    print()
    
    # Add subAgents at top level
    added_keys = []
    config["subAgents"] = sub_agents
    added_keys.append("subAgents")
    print(f"Added 'subAgents' key with {len(sub_agents)} entries")
    
    # Add spawn_rules to gateway section if not present
    if "gateway" not in config:
        config["gateway"] = {}
    
    if "spawn_rules" not in config["gateway"]:
        config["gateway"]["spawn_rules"] = spawn_rules
        added_keys.append("gateway.spawn_rules")
        print(f"Added 'gateway.spawn_rules' with:")
        for key, value in spawn_rules.items():
            print(f"  - {key}: {value}")
    else:
        # Merge spawn_rules
        existing = config["gateway"]["spawn_rules"]
        for key, value in spawn_rules.items():
            if key not in existing:
                existing[key] = value
        print(f"Merged spawn_rules into existing gateway.spawn_rules")
    
    # Validate result is valid JSON (it will be since we used json.load/dict)
    try:
        json.dumps(config)
        print()
        print("✓ Result is valid JSON")
    except json.JSONDecodeError as e:
        print(f"ERROR: Invalid JSON after merge: {e}")
        # Restore backup
        shutil.copy2(backup_path, openclaw_path)
        print(f"Restored backup to {openclaw_path}")
        return 1
    
    # Write updated config
    with open(openclaw_path, 'w') as f:
        json.dump(config, f, indent=2)
    
    print()
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    print(f"Updated: {openclaw_path}")
    print(f"Backup: {backup_path}")
    print(f"Added keys: {', '.join(added_keys)}")
    print()
    print("Sub-agents added:")
    for agent in sub_agents:
        print(f"  - {agent['id']} (parent: {agent['parent']}, model: {agent['model']})")
    print()
    print("Spawn rules added to gateway:")
    for key, value in spawn_rules.items():
        print(f"  - {key}: {value}")
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
