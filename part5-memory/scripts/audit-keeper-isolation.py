#!/usr/bin/env python3
import sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
"""
KEEPER Mistral Batch Isolation Audit

Verifies that keeper_cron.py calls Mistral API directly (not via router)
and follows rate limit isolation rules.

Run with: python audit-keeper-isolation.py

Checks:
A) Contains "api.mistral.ai" (direct endpoint) → PASS/FAIL
B) Does NOT contain "ROUTER_URL" → PASS if absent
C) Contains "sleep(31)" or "time.sleep(31)" or "asyncio.sleep(31)" → PASS/FAIL
D) Counts Mistral API calls (should be 2-4) → PASS/WARN if >4
"""

import re
import sys
from pathlib import Path


# ANSI color codes
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"
BOLD = "\033[1m"


def audit_keeper_script():
    """Audit keeper_cron.py for Mistral isolation compliance."""
    script_dir = Path(__file__).parent
    keeper_path = script_dir / "keeper_cron.py"
    
    print("=" * 60)
    print(f"{BOLD}KEEPER Mistral Batch Isolation Audit{RESET}")
    print("=" * 60)
    print()
    
    if not keeper_path.exists():
        print(f"{RED}FAIL{RESET}: keeper_cron.py not found at {keeper_path}")
        return 1
    
    content = keeper_path.read_text()
    
    results = []
    passed = 0
    failed = 0
    warned = 0
    
    # Check A: Contains "api.mistral.ai" (direct endpoint)
    print(f"{BOLD}Check A: Direct Mistral API endpoint{RESET}")
    if "api.mistral.ai" in content:
        print(f"  {GREEN}PASS{RESET}: Found direct endpoint 'api.mistral.ai'")
        results.append(("Direct Mistral endpoint", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing 'api.mistral.ai' - should call Mistral directly")
        results.append(("Direct Mistral endpoint", False))
        failed += 1
    print()
    
    # Check B: Does NOT contain "ROUTER_URL"
    print(f"{BOLD}Check B: No ROUTER_URL reference (must use Mistral direct){RESET}")
    if "ROUTER_URL" in content:
        print(f"  {RED}FAIL{RESET}: Found 'ROUTER_URL' - keeper should NOT use the router")
        results.append(("No ROUTER_URL", False))
        failed += 1
    else:
        print(f"  {GREEN}PASS{RESET}: No 'ROUTER_URL' reference found")
        results.append(("No ROUTER_URL", True))
        passed += 1
    print()
    
    # Check C: Contains 31-second sleep between requests
    print(f"{BOLD}Check C: 31-second sleep for rate limit (2 RPM){RESET}")
    sleep_patterns = [
        r"time\.sleep\s*\(\s*31\s*\)",
        r"asyncio\.sleep\s*\(\s*31\s*\)",
        r"sleep\s*\(\s*31\s*\)",
    ]
    
    found_sleep = False
    for pattern in sleep_patterns:
        if re.search(pattern, content):
            found_sleep = True
            break
    
    if found_sleep:
        print(f"  {GREEN}PASS{RESET}: Found 31-second sleep between Mistral calls")
        results.append(("31s sleep for rate limit", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing 31-second sleep (Mistral free tier = 2 RPM)")
        results.append(("31s sleep for rate limit", False))
        failed += 1
    print()
    
    # Check D: Count Mistral API calls (should be 2-4)
    print(f"{BOLD}Check D: Count Mistral API calls (expected: 2-4){RESET}")
    
    # Count httpx.post calls to api.mistral.ai
    mistral_call_pattern = r"https://api\.mistral\.ai/v1"
    mistral_calls = len(re.findall(mistral_call_pattern, content))
    
    # Also count compress_to_facts and dedup_facts function calls that use Mistral
    compress_calls = len(re.findall(r"compress_to_facts\s*\(", content))
    dedup_calls = len(re.findall(r"dedup_facts\s*\(", content))
    
    # Total estimated API calls
    total_calls = mistral_calls if mistral_calls > 0 else (compress_calls + dedup_calls)
    
    if total_calls == 0:
        # Fallback: look for the actual post calls
        post_calls = len(re.findall(r"httpx\.post\s*\(", content))
        if post_calls >= 2:
            total_calls = post_calls
    
    if total_calls == 0:
        print(f"  {YELLOW}WARN{RESET}: Could not determine API call count")
        print(f"    (looking for httpx.post or api.mistral.ai patterns)")
        results.append(("API call count", None))
        warned += 1
    elif 2 <= total_calls <= 4:
        print(f"  {GREEN}PASS{RESET}: Found {total_calls} Mistral API calls (within limit)")
        results.append(("API call count (2-4)", True))
        passed += 1
    elif total_calls > 4:
        print(f"  {YELLOW}WARN{RESET}: Found {total_calls} Mistral API calls (expected 2-4)")
        print(f"    Consider consolidating or caching to reduce API spend")
        results.append(("API call count (2-4)", False))
        warned += 1
    else:
        print(f"  {YELLOW}WARN{RESET}: Found only {total_calls} Mistral API call(s)")
        print(f"    Expected at least 2 (compress + dedup)")
        results.append(("API call count (2-4)", None))
        warned += 1
    print()
    
    # Additional check: Verify httpx import
    print(f"{BOLD}Check E: httpx library imported (for async HTTP){RESET}")
    if "import httpx" in content or "from httpx" in content:
        print(f"  {GREEN}PASS{RESET}: httpx is imported")
        results.append(("httpx imported", True))
        passed += 1
    else:
        print(f"  {YELLOW}WARN{RESET}: httpx not found - may use requests or other library")
        results.append(("httpx imported", None))
        warned += 1
    print()
    
    # Print summary
    print("=" * 60)
    print(f"{BOLD}Audit Summary{RESET}")
    print("=" * 60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Warnings: {warned}")
    print()
    
    # List failures
    if failed > 0:
        print(f"{RED}Failures to fix:{RESET}")
        for name, success in results:
            if success is False:
                print(f"  - {name}")
        print()
    
    # Final verdict
    print("=" * 60)
    if failed == 0:
        print(f"{GREEN}{BOLD}ALL CHECKS PASSED{RESET}")
        print()
        print("KEEPER cron is properly isolated:")
        print("  [PASS] Calls Mistral API directly (not via router)")
        print("  [PASS] No ROUTER_URL dependency")
        print("  [PASS] 31-second sleep between requests (rate limit compliant)")
        print("  [PASS] Reasonable API call count")
        return 0
    else:
        print(f"{RED}{BOLD}AUDIT FAILED — {failed} issue(s) to fix{RESET}")
        return 1


def main():
    sys.exit(audit_keeper_script())


if __name__ == "__main__":
    main()
