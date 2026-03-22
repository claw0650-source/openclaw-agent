#!/usr/bin/env python3
"""
Validate sub-agent configuration in openclaw.json

Checks:
- subAgents array has exactly 5 entries → PASS/FAIL
- Each entry has: id, parent, model, tools_allow, tools_deny → PASS/FAIL
- gateway.spawn_rules.maxSpawnDepth == 2 → PASS/FAIL
- gateway.spawn_rules.loopDetection == true → PASS/FAIL

Usage: python validate-subagent-config.py [path_to_openclaw.json]
"""

import json
import sys
from pathlib import Path


# ANSI color codes
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"
BOLD = "\033[1m"


def main():
    # Determine path
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    
    if len(sys.argv) > 1:
        openclaw_path = Path(sys.argv[1])
    else:
        openclaw_path = project_root / "part2-vm" / "config" / "openclaw.json"
    
    print("=" * 60)
    print(f"{BOLD}Validate Sub-Agent Configuration{RESET}")
    print("=" * 60)
    print()
    
    # Check file exists
    if not openclaw_path.exists():
        print(f"{RED}ERROR{RESET}: openclaw.json not found at {openclaw_path}")
        return 1
    
    # Load config
    try:
        with open(openclaw_path, 'r') as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        print(f"{RED}ERROR{RESET}: Invalid JSON: {e}")
        return 1
    
    passed = 0
    failed = 0
    
    # Check 1: subAgents array has exactly 5 entries
    print(f"{BOLD}Check 1: subAgents array has exactly 5 entries{RESET}")
    sub_agents = config.get("subAgents", [])
    
    if len(sub_agents) == 5:
        print(f"  {GREEN}PASS{RESET}: Found {len(sub_agents)} sub-agents")
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Expected 5 sub-agents, found {len(sub_agents)}")
        failed += 1
    print()
    
    # Check 2: Each entry has required fields
    print(f"{BOLD}Check 2: Each sub-agent has required fields{RESET}")
    required_fields = ["id", "parent", "model", "tools_allow", "tools_deny"]
    all_have_fields = True
    
    for i, agent in enumerate(sub_agents):
        missing = [f for f in required_fields if f not in agent]
        if missing:
            print(f"  {RED}FAIL{RESET}: Agent {i} ({agent.get('id', 'unknown')}) missing: {missing}")
            all_have_fields = False
    
    if all_have_fields:
        print(f"  {GREEN}PASS{RESET}: All {len(sub_agents)} sub-agents have required fields")
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 3: gateway.spawn_rules.maxSpawnDepth == 2
    print(f"{BOLD}Check 3: gateway.spawn_rules.maxSpawnDepth == 2{RESET}")
    gateway = config.get("gateway", {})
    spawn_rules = gateway.get("spawn_rules", {})
    max_spawn_depth = spawn_rules.get("maxSpawnDepth")
    
    if max_spawn_depth == 2:
        print(f"  {GREEN}PASS{RESET}: maxSpawnDepth = 2")
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Expected maxSpawnDepth = 2, found {max_spawn_depth}")
        failed += 1
    print()
    
    # Check 4: gateway.spawn_rules.maxChildrenPerAgent == 5
    print(f"{BOLD}Check 4: gateway.spawn_rules.maxChildrenPerAgent == 5{RESET}")
    max_children = spawn_rules.get("maxChildrenPerAgent")
    
    if max_children == 5:
        print(f"  {GREEN}PASS{RESET}: maxChildrenPerAgent = 5")
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Expected maxChildrenPerAgent = 5, found {max_children}")
        failed += 1
    print()
    
    # Check 5: gateway.spawn_rules.maxConcurrent == 8
    print(f"{BOLD}Check 5: gateway.spawn_rules.maxConcurrent == 8{RESET}")
    max_concurrent = spawn_rules.get("maxConcurrent")
    
    if max_concurrent == 8:
        print(f"  {GREEN}PASS{RESET}: maxConcurrent = 8")
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Expected maxConcurrent = 8, found {max_concurrent}")
        failed += 1
    print()
    
    # Check 6: gateway.spawn_rules.loopDetection == true
    print(f"{BOLD}Check 6: gateway.spawn_rules.loopDetection == true{RESET}")
    loop_detection = spawn_rules.get("loopDetection")
    
    if loop_detection is True:
        print(f"  {GREEN}PASS{RESET}: loopDetection = true")
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Expected loopDetection = true, found {loop_detection}")
        failed += 1
    print()
    
    # Print summary
    print("=" * 60)
    print(f"{BOLD}Summary{RESET}")
    print("=" * 60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print()
    
    if failed == 0:
        print(f"{GREEN}{BOLD}ALL CHECKS PASSED{RESET}")
        print()
        print("Sub-agent configuration is valid:")
        print(f"  ✓ 5 sub-agents defined")
        print(f"  ✓ All required fields present")
        print(f"  ✓ Spawn rules configured correctly")
        return 0
    else:
        print(f"{RED}{BOLD}VALIDATION FAILED — {failed} issue(s) to fix{RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
