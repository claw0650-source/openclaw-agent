#!/usr/bin/env python3
"""
OpenClaw HF Spaces - Pre-Deployment Checklist

A Python script (no dependencies beyond stdlib) that runs before deploying to HuggingFace.

Run with: python pre-deploy-checklist.py

Checks:
1. huggingface-cli is installed → pass/fail
2. HF_TOKEN env var is set → pass/fail
3. WORKER_SECRET env var is set → pass/fail
4. HF_USERNAME env var is set → pass/fail
5. For each of 7 Spaces: Dockerfile + app.py + requirements.txt all exist → pass/fail
6. No Dockerfile contains ROUTER_URL_FROM_PART1_BUILD_REPORT → pass/fail
7. build-reports/part1-router.md exists (router must be live before deploying) → pass/fail
8. build-reports/part5-memory.md exists (DB must be ready) → pass/fail

Prints summary then:
  READY TO DEPLOY — run deploy-all-spaces.sh
  NOT READY — fix N issues first
"""

import os
import sys
import subprocess
from pathlib import Path


# ANSI color codes
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
RESET = "\033[0m"
BOLD = "\033[1m"


def check_huggingface_cli():
    """Check 1: huggingface-cli is installed."""
    try:
        result = subprocess.run(
            ["huggingface-cli", "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            return True, result.stdout.strip()
        return False, f"Exit code: {result.returncode}"
    except FileNotFoundError:
        return False, "huggingface-cli not found in PATH"
    except subprocess.TimeoutExpired:
        return False, "Command timed out"
    except Exception as e:
        return False, str(e)


def check_env_var(name, description):
    """Check if an environment variable is set."""
    value = os.environ.get(name)
    if value:
        # Mask the value for display
        masked = value[:3] + "***" if len(value) > 3 else "***"
        return True, f"{description}={masked}"
    return False, f"{description} not set"


def check_space_files(space_name, spaces_dir):
    """Check 5: For each Space, verify required files exist."""
    space_dir = spaces_dir / space_name
    required_files = ["Dockerfile", "app.py", "requirements.txt"]
    missing = []
    
    for filename in required_files:
        filepath = space_dir / filename
        # llm-worker uses nginx.conf instead of app.py
        if space_name == "llm-worker" and filename == "app.py":
            filepath = space_dir / "nginx.conf"
            filename = "nginx.conf"
        
        if not filepath.exists():
            missing.append(filename)
    
    if missing:
        return False, f"Missing: {', '.join(missing)}"
    return True, "All required files present"


def check_no_router_url_in_dockerfiles(spaces_dir):
    """Check 6: No Dockerfile contains ROUTER_URL_FROM_PART1_BUILD_REPORT."""
    spaces = [
        "llm-worker", "pdf-worker", "embed-worker",
        "browser-worker", "code-sandbox", "media-worker", "doctor-space"
    ]
    
    found_in = []
    for space_name in spaces:
        dockerfile = spaces_dir / space_name / "Dockerfile"
        if dockerfile.exists():
            content = dockerfile.read_text()
            if "ROUTER_URL_FROM_PART1_BUILD_REPORT" in content:
                found_in.append(space_name)
    
    if found_in:
        return False, f"Found in: {', '.join(found_in)}"
    return True, "No placeholder URLs found"


def check_build_report(filename, description):
    """Check if a build report exists."""
    filepath = Path(filename)
    if filepath.exists():
        return True, f"{description} exists"
    return False, f"{description} not found: {filepath}"


def main():
    """Run all pre-deployment checks."""
    print("=" * 60)
    print(f"{BOLD}OpenClaw HF Spaces - Pre-Deployment Checklist{RESET}")
    print("=" * 60)
    print()
    
    # Get script directory and project root
    script_dir = Path(__file__).parent
    spaces_dir = script_dir.parent
    project_root = spaces_dir.parent
    
    results = []
    passed = 0
    failed = 0
    
    # Check 1: huggingface-cli is installed
    print(f"{BOLD}Check 1: huggingface-cli installation{RESET}")
    success, message = check_huggingface_cli()
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("huggingface-cli installed", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 2: HF_TOKEN env var
    print(f"{BOLD}Check 2: HF_TOKEN environment variable{RESET}")
    success, message = check_env_var("HF_TOKEN", "HF_TOKEN")
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("HF_TOKEN set", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 3: WORKER_SECRET env var
    print(f"{BOLD}Check 3: WORKER_SECRET environment variable{RESET}")
    success, message = check_env_var("WORKER_SECRET", "WORKER_SECRET")
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("WORKER_SECRET set", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 4: HF_USERNAME env var
    print(f"{BOLD}Check 4: HF_USERNAME environment variable{RESET}")
    success, message = check_env_var("HF_USERNAME", "HF_USERNAME")
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("HF_USERNAME set", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 5: Space files exist
    print(f"{BOLD}Check 5: Space files (Dockerfile + app.py + requirements.txt){RESET}")
    spaces = [
        "llm-worker", "pdf-worker", "embed-worker",
        "browser-worker", "code-sandbox", "media-worker", "doctor-space"
    ]
    space_results = []
    for space_name in spaces:
        success, message = check_space_files(space_name, spaces_dir)
        status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
        print(f"  {space_name}: {status} - {message}")
        space_results.append((space_name, success))
        if success:
            passed += 1
        else:
            failed += 1
    results.append(("All space files present", all(r[1] for r in space_results)))
    print()
    
    # Check 6: No placeholder URLs in Dockerfiles
    print(f"{BOLD}Check 6: No placeholder ROUTER_URL in Dockerfiles{RESET}")
    success, message = check_no_router_url_in_dockerfiles(spaces_dir)
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("No placeholder URLs", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 7: build-reports/part1-router.md exists
    print(f"{BOLD}Check 7: Part 1 build report (router must be live){RESET}")
    router_report = project_root / "build-reports" / "part1-router.md"
    success, message = check_build_report(router_report, "part1-router.md")
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("Part 1 router report exists", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Check 8: build-reports/part5-memory.md exists
    print(f"{BOLD}Check 8: Part 5 build report (DB must be ready){RESET}")
    memory_report = project_root / "build-reports" / "part5-memory.md"
    success, message = check_build_report(memory_report, "part5-memory.md")
    status = f"{GREEN}PASS{RESET}" if success else f"{RED}FAIL{RESET}"
    print(f"  {status}: {message}")
    results.append(("Part 5 memory report exists", success))
    if success:
        passed += 1
    else:
        failed += 1
    print()
    
    # Print summary
    print("=" * 60)
    print(f"{BOLD}Summary{RESET}")
    print("=" * 60)
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print()
    
    # List failures
    if failed > 0:
        print(f"{RED}Issues to fix:{RESET}")
        for name, success in results:
            if not success:
                print(f"  - {name}")
        print()
    
    # Final verdict
    print("=" * 60)
    if failed == 0:
        print(f"{GREEN}{BOLD}READY TO DEPLOY — run deploy-all-spaces.sh{RESET}")
        print()
        print(f"Command: {BOLD}./scripts/deploy-all-spaces.sh $HF_USERNAME $WORKER_SECRET{RESET}")
        return 0
    else:
        print(f"{RED}{BOLD}NOT READY — fix {failed} issue(s) first{RESET}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
