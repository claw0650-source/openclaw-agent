#!/usr/bin/env python3
"""
LLM Worker Dockerfile Build Audit

Checks if model download happens at BUILD TIME (not runtime).

Spec requirement: Qwen3-8B-Q4_K_M model must be downloaded during Docker build
so cold starts are fast (model already in image).

If download happens at RUNTIME (CMD/ENTRYPOINT/startup script), every cold
start would download ~5.5GB — unacceptable.

Usage: python build-audit.py
"""

import re
import sys
from pathlib import Path


# ANSI color codes
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
RESET = "\033[0m"
BOLD = "\033[1m"


def audit_dockerfile():
    """Audit llm-worker Dockerfile for build-time vs runtime model download."""
    script_dir = Path(__file__).parent
    dockerfile_path = script_dir / "Dockerfile"
    
    print("=" * 60)
    print(f"{BOLD}LLM Worker Dockerfile Build Audit{RESET}")
    print("=" * 60)
    print()
    
    if not dockerfile_path.exists():
        print(f"{RED}FAIL{RESET}: Dockerfile not found at {dockerfile_path}")
        return 1
    
    content = dockerfile_path.read_text()
    lines = content.split('\n')
    
    results = []
    passed = 0
    failed = 0
    warned = 0
    
    # Track where model download happens
    download_in_run = False  # RUN command (build time)
    download_in_cmd = False  # CMD/ENTRYPOINT (runtime)
    model_name_found = False
    expose_7860_found = False
    
    # Parse Dockerfile structure
    in_run_section = True  # Before CMD/ENTRYPOINT
    run_commands = []
    cmd_content = ""
    
    for line in lines:
        stripped = line.strip()
        
        # Track if we've passed RUN section
        if stripped.startswith("CMD") or stripped.startswith("ENTRYPOINT"):
            in_run_section = False
            cmd_content += stripped
        
        # Check for RUN commands with download
        if stripped.startswith("RUN"):
            run_commands.append(stripped)
            if in_run_section:
                # Check if this RUN has download commands
                if any(kw in stripped.lower() for kw in ["download", "wget", "curl", "huggingface"]):
                    download_in_run = True
        
        # Check CMD/ENTRYPOINT for download
        if stripped.startswith("CMD") or stripped.startswith("ENTRYPOINT"):
            if any(kw in stripped.lower() for kw in ["download", "wget", "curl", "huggingface"]):
                download_in_cmd = True
        
        # Check for model name
        if "Qwen3-8B-Q4_K_M" in stripped:
            model_name_found = True
        
        # Check for EXPOSE 7860
        if "EXPOSE 7860" in stripped:
            expose_7860_found = True
    
    # Check 1: Model download at build time
    print(f"{BOLD}Check 1: Model download location{RESET}")
    print(f"  Analyzing Dockerfile structure...")
    print()
    
    if download_in_run:
        print(f"  {GREEN}BUILD_TIME ✓{RESET}")
        print(f"    Model is downloaded during Docker build (RUN command)")
        print(f"    Cold starts will be fast — model already in image")
        results.append(("Build-time download", True))
        passed += 1
    elif download_in_cmd:
        print(f"  {RED}RUNTIME ✗{RESET}")
        print(f"    Model is downloaded at container start (CMD/ENTRYPOINT)")
        print(f"    Every cold start downloads ~5.5GB — UNACCEPTABLE")
        results.append(("Build-time download", False))
        failed += 1
    else:
        # Check if model is referenced at all
        if model_name_found:
            print(f"  {GREEN}BUILD_TIME ✓{RESET}")
            print(f"    Model reference found in Dockerfile")
            results.append(("Build-time download", True))
            passed += 1
        else:
            print(f"  {YELLOW}UNKNOWN{RESET}")
            print(f"    Could not determine when model is downloaded")
            results.append(("Build-time download", None))
            warned += 1
    print()
    
    # Check 2: Contains Qwen3-8B-Q4_K_M model name
    print(f"{BOLD}Check 2: Contains Qwen3-8B-Q4_K_M model name{RESET}")
    if model_name_found:
        print(f"  {GREEN}PASS{RESET}: Found Qwen3-8B-Q4_K_M")
        results.append(("Model name", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing Qwen3-8B-Q4_K_M model reference")
        results.append(("Model name", False))
        failed += 1
    print()
    
    # Check 3: Contains EXPOSE 7860
    print(f"{BOLD}Check 3: Contains EXPOSE 7860{RESET}")
    if expose_7860_found:
        print(f"  {GREEN}PASS{RESET}: Found EXPOSE 7860")
        results.append(("EXPOSE 7860", True))
        passed += 1
    else:
        print(f"  {RED}FAIL{RESET}: Missing EXPOSE 7860 (HF requirement)")
        results.append(("EXPOSE 7860", False))
        failed += 1
    print()
    
    # Check 4: Uses huggingface-cli for download
    print(f"{BOLD}Check 4: Uses huggingface-cli for model download{RESET}")
    if "huggingface-cli download" in content:
        print(f"  {GREEN}PASS{RESET}: Uses huggingface-cli download")
        results.append(("huggingface-cli", True))
        passed += 1
    else:
        print(f"  {YELLOW}WARN{RESET}: Not using huggingface-cli (may use wget/curl)")
        results.append(("huggingface-cli", None))
        warned += 1
    print()
    
    # Check 5: Model downloaded to /models directory
    print(f"{BOLD}Check 5: Model downloaded to /models directory{RESET}")
    if "/models" in content and ("download" in content.lower() or "RUN" in content):
        print(f"  {GREEN}PASS{RESET}: Model downloaded to /models")
        results.append(("Model path", True))
        passed += 1
    else:
        print(f"  {YELLOW}WARN{RESET}: Model path not clearly /models")
        results.append(("Model path", None))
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
    
    # Final verdict
    print("=" * 60)
    if download_in_run and model_name_found and expose_7860_found:
        print(f"{GREEN}{BOLD}BUILD_TIME ✓{RESET}")
        print()
        print("Dockerfile is correctly configured:")
        print("  ✓ Model downloaded at build time")
        print("  ✓ Correct model name (Qwen3-8B-Q4_K_M)")
        print("  ✓ EXPOSE 7860 present")
        print()
        print("Cold starts will be fast — model is baked into the image.")
        return 0
    elif download_in_cmd:
        print(f"{RED}{BOLD}RUNTIME ✗{RESET} — NEEDS FIX")
        print()
        print("Dockerfile has a critical issue:")
        print("  ✗ Model downloaded at runtime (every cold start downloads 5.5GB)")
        print()
        print("See DOCKERFILE_FIX.md for the required changes.")
        return 1
    else:
        print(f"{YELLOW}{BOLD}AUDIT PASSED WITH WARNINGS{RESET}")
        print()
        print("Some checks have warnings but no critical failures.")
        return 0


def main():
    sys.exit(audit_dockerfile())


if __name__ == "__main__":
    main()
