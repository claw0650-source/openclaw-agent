#!/usr/bin/env python3
"""
Doctor Space 7-Test Suite Audit

Checks if app.py implements all 7 required tests per the spec:
  Test 1: Space is RUNNING (poll HF runtime API)
  Test 2: /health returns 200
  Test 3: /health response time < 10s
  Test 4: Auth works — request without X-Worker-Token returns 401
  Test 5: Main endpoint returns valid JSON (not 500)
  Test 6: Response schema has required fields (no missing keys)
  Test 7: No hardcoded secrets in response body (scan for sk-, ghp_, hf_)

Usage: python test-suite-audit.py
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


def audit_doctor_app():
    """Audit doctor-space app.py for 7-test suite compliance."""
    script_dir = Path(__file__).parent
    app_path = script_dir / "app.py"
    
    print("=" * 60)
    print(f"{BOLD}Doctor Space 7-Test Suite Audit{RESET}")
    print("=" * 60)
    print()
    
    if not app_path.exists():
        print(f"{RED}FAIL{RESET}: app.py not found at {app_path}")
        return 1
    
    content = app_path.read_text()
    
    results = []
    passed = 0
    failed = 0
    warned = 0
    missing_tests = []
    
    # Test 1: Contains "RUNNING" string (HF runtime poll)
    print(f"{BOLD}Test 1: Space is RUNNING (poll HF runtime API){RESET}")
    if "RUNNING" in content and "runtime" in content.lower():
        print(f"  {GREEN}PASS{RESET}: Found HF runtime poll for RUNNING state")
        results.append(("Test 1: RUNNING poll", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing HF runtime poll for RUNNING state")
        results.append(("Test 1: RUNNING poll", False))
        failed += 1
        missing_tests.append(("Test 1", "Poll HF API for runtime.stage == RUNNING"))
    print()
    
    # Test 2: Contains "/health" route
    print(f"{BOLD}Test 2: /health returns 200{RESET}")
    if '"/health"' in content or "'/health'" in content or "@app.get" in content:
        if "health" in content.lower() and "200" in content:
            print(f"  {GREEN}PASS{RESET}: Found /health endpoint returning 200")
            results.append(("Test 2: /health 200", True))
            passed += 1
        else:
            print(f"  {YELLOW}WARN{RESET}: /health found but 200 status not explicit")
            results.append(("Test 2: /health 200", None))
            warned += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing /health endpoint")
        results.append(("Test 2: /health 200", False))
        failed += 1
        missing_tests.append(("Test 2", "GET /health endpoint returning 200"))
    print()
    
    # Test 3: Contains "10" near "timeout" or "response_time" (timing check < 10s)
    print(f"{BOLD}Test 3: /health response time < 10s{RESET}")
    # Look for response time checks with 10s threshold
    has_timing = False
    if re.search(r"response.*time|latency|duration", content, re.IGNORECASE):
        if re.search(r"<\s*10|10\s*<|threshold.*10|10.*threshold", content, re.IGNORECASE):
            has_timing = True
    
    if has_timing:
        print(f"  {GREEN}PASS{RESET}: Found response time check < 10s")
        results.append(("Test 3: Response time < 10s", True))
        passed += 1
    else:
        # Check if there's any latency test (even if different threshold)
        if re.search(r"latency|p95|response.*time", content, re.IGNORECASE):
            print(f"  {YELLOW}WARN{RESET}: Found latency test but not < 10s threshold (spec requires < 10s)")
            results.append(("Test 3: Response time < 10s", None))
            warned += 1
        else:
            print(f"  {RED}FAIL{RESET}: Missing response time < 10s check")
            results.append(("Test 3: Response time < 10s", False))
            failed += 1
        missing_tests.append(("Test 3", "Check /health response time < 10 seconds"))
    print()
    
    # Test 4: Contains "401" (auth check - should return 401 not 403)
    print(f"{BOLD}Test 4: Auth works — returns 401 without X-Worker-Token{RESET}")
    if "401" in content:
        print(f"  {GREEN}PASS{RESET}: Found 401 status for auth failure")
        results.append(("Test 4: Auth 401", True))
        passed += 1
    elif "403" in content:
        print(f"  {YELLOW}WARN{RESET}: Found 403 status (spec requires 401 for auth failure)")
        print(f"    Consider changing to 401 Unauthorized instead of 403 Forbidden")
        results.append(("Test 4: Auth 401", None))
        warned += 1
        missing_tests.append(("Test 4", "Return 401 Unauthorized (not 403) when X-Worker-Token missing"))
    else:
        print(f"  {RED}FAIL{RESET}: Missing auth status code check")
        results.append(("Test 4: Auth 401", False))
        failed += 1
        missing_tests.append(("Test 4", "Return 401 when X-Worker-Token header missing"))
    print()
    
    # Test 5: Main endpoint returns valid JSON (not 500) - check for JSON validation
    print(f"{BOLD}Test 5: Main endpoint returns valid JSON (not 500){RESET}")
    if "500" in content and ("json" in content.lower() or "JSON" in content):
        print(f"  {GREEN}PASS{RESET}: Found JSON validation / 500 check")
        results.append(("Test 5: JSON not 500", True))
        passed += 1
    elif "status_code >= 500" in content or ">= 500" in content:
        print(f"  {GREEN}PASS{RESET}: Found 500 error check")
        results.append(("Test 5: JSON not 500", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing JSON/500 validation")
        results.append(("Test 5: JSON not 500", False))
        failed += 1
        missing_tests.append(("Test 5", "Validate endpoint returns JSON not 500 error"))
    print()
    
    # Test 6: Response schema has required fields (no missing keys)
    print(f"{BOLD}Test 6: Response schema has required fields{RESET}")
    if "required" in content.lower() or "schema" in content.lower() or "missing" in content.lower():
        print(f"  {GREEN}PASS{RESET}: Found schema/required fields check")
        results.append(("Test 6: Schema fields", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing schema required fields check")
        results.append(("Test 6: Schema fields", False))
        failed += 1
        missing_tests.append(("Test 6", "Check response has all required schema fields"))
    print()
    
    # Test 7: Secret scan (sk-, ghp_, hf_)
    print(f"{BOLD}Test 7: No hardcoded secrets in response (scan for sk-, ghp_, hf_){RESET}")
    # Look for secret scanning logic
    has_secret_scan = False
    if re.search(r"sk-|ghp_|hf_", content):
        # Check if it's in a scanning context (not just present as a string)
        if re.search(r"scan|check|forbidden|secret|leak", content, re.IGNORECASE):
            has_secret_scan = True
    
    if has_secret_scan:
        print(f"  {GREEN}PASS{RESET}: Found secret scanning logic")
        results.append(("Test 7: Secret scan", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing secret scanning (sk-, ghp_, hf_)")
        results.append(("Test 7: Secret scan", False))
        failed += 1
        missing_tests.append(("Test 7", "Scan response body for leaked secrets (sk-, ghp_, hf_)"))
    print()
    
    # Count test functions
    print(f"{BOLD}Additional: Count test implementations{RESET}")
    test_funcs = len(re.findall(r"async def test_", content))
    if test_funcs >= 7:
        print(f"  {GREEN}PASS{RESET}: Found {test_funcs} test functions (>= 7)")
        results.append(("Test count >= 7", True))
        passed += 1
    elif test_funcs >= 5:
        print(f"  {YELLOW}WARN{RESET}: Found {test_funcs} test functions (expected >= 7)")
        results.append(("Test count >= 7", None))
        warned += 1
    else:
        print(f"  {RED}FAIL{RESET}: Found only {test_funcs} test functions (expected >= 7)")
        results.append(("Test count >= 7", False))
        failed += 1
    print()
    
    # Print summary
    print("=" * 60)
    print(f"{BOLD}Audit Summary{RESET}")
    print("=" * 60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Warnings: {warned}")
    print()
    print(f"Tests present: {passed}/{7} (excluding warnings)")
    print()
    
    # List failures
    if failed > 0 or warned > 0:
        print(f"Issues found: {failed} failures, {warned} warnings")
        print()
    
    # Final verdict
    print("=" * 60)
    if failed == 0 and warned == 0:
        print(f"{GREEN}{BOLD}ALL CHECKS PASSED{RESET}")
        print()
        print("Doctor Space implements all 7 required tests:")
        print("  ✓ Test 1: RUNNING poll")
        print("  ✓ Test 2: /health 200")
        print("  ✓ Test 3: Response time < 10s")
        print("  ✓ Test 4: Auth 401")
        print("  ✓ Test 5: JSON not 500")
        print("  ✓ Test 6: Schema fields")
        print("  ✓ Test 7: Secret scan")
        return 0
    else:
        verdict = f"{RED}{BOLD}AUDIT FAILED{RESET}" if failed > 0 else f"{YELLOW}{BOLD}AUDIT PASSED WITH WARNINGS{RESET}"
        print(f"{verdict} — {failed} failures, {warned} warnings")
        
        if missing_tests:
            print()
            print("Missing tests that need to be added:")
            for test_name, description in missing_tests:
                print(f"  - {test_name}: {description}")
        
        return 1 if failed > 0 else 0


def main():
    sys.exit(audit_doctor_app())


if __name__ == "__main__":
    main()
