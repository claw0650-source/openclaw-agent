#!/usr/bin/env python3
"""
build_loop.py - 14-step BUILDER self-growing loop orchestrator.

HARD RULES:
  1. BUILDER never runs exec on VM - only gh cs ssh --command
  2. BUILDER never pushes to main - always PR
  3. /tmp/builder_building mutex: set at step 3, cleared at step 13
  4. Space naming: {HF_USERNAME}/worker-{type}-{int(time.time())}
  5. PR body must contain standalone line: SPACE_URL=https://...
  6. Codespace force-stopped if elapsed > 1800s
  7. Every outcome written to MEMORY.md
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))

from gap_detector import read_gaps
from spec_writer import write_spec
from codespace_manager import get_or_create, stop_codespace, run_command, check_timeout
from space_deployer import deploy_space
from pr_manager import build_pr_body, create_pr, poll_pr_status

MUTEX_PATH = "/tmp/builder_building"
PAUSE_PATH = "/tmp/builder_paused"
SPEC_DIR = "/tmp/builder_spec"
PR_POLL_TIMEOUT = 1500    # 25 min
HEALTH_MONITOR_SECS = 600  # 10 min post-merge health check


def _notify(level, message, silent=False):
    shared = os.path.join(os.path.dirname(__file__), "..", "..", "shared", "notify.py")
    if os.path.exists(shared):
        args = [sys.executable, shared, level, message]
        if silent or level == "info":
            args.append("--silent")
        try:
            subprocess.run(args, timeout=15)
            return
        except Exception:
            pass
    prefix = {"info": "[INFO]", "warn": "[WARN]", "fatal": "[FATAL]"}.get(level, f"[{level.upper()}]")
    print(f"{prefix} {message}")


def _write_memory(memory_path, entry):
    try:
        with open(memory_path, "a", encoding="utf-8") as f:
            ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            f.write(f"\n[{ts}] {entry}\n")
    except Exception as e:
        print(f"[build_loop] Warning: could not write MEMORY.md: {e}")


def _acquire_mutex():
    if os.path.exists(MUTEX_PATH):
        try:
            content = open(MUTEX_PATH).read().strip()
        except Exception:
            content = "unknown"
        print(f"[build_loop] Mutex already set (pid={content}). Aborting.")
        return False
    with open(MUTEX_PATH, "w") as f:
        f.write(str(os.getpid()))
    return True


def _release_mutex():
    try:
        os.remove(MUTEX_PATH)
        print("[build_loop] Mutex released.")
    except FileNotFoundError:
        pass


def _gh_create_branch(workers_repo, branch_name, space_name, space_url):
    """Create branch + commit on WORKERS_REPO via GitHub API (no VM exec)."""
    try:
        import base64
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
        if not token:
            raise EnvironmentError("GH_TOKEN not set")
        owner, repo = workers_repo.split("/", 1)

        def gh_req(method, path, body=None):
            url = f"https://api.github.com{path}"
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(url, data=data, headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
            }, method=method)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())

        ref_data = gh_req("GET", f"/repos/{owner}/{repo}/git/refs/heads/main")
        main_sha = ref_data["object"]["sha"]
        gh_req("POST", f"/repos/{owner}/{repo}/git/refs", {
            "ref": f"refs/heads/{branch_name}", "sha": main_sha,
        })
        print(f"[build_loop] Created branch {branch_name}")

        file_content = base64.b64encode(
            f"space_name={space_name}\nspace_url={space_url}\n".encode()
        ).decode()
        gh_req("PUT", f"/repos/{owner}/{repo}/contents/spaces/{space_name}.txt", {
            "message": f"feat: register {space_name}",
            "content": file_content,
            "branch": branch_name,
        })
        print(f"[build_loop] Committed space entry to {branch_name}")
        return True
    except Exception as e:
        print(f"[build_loop] Branch creation failed: {e}", file=sys.stderr)
        return False


def _trigger_revert(workers_repo):
    try:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
        owner, repo = workers_repo.split("/", 1)
        url = f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/revert.yml/dispatches"
        payload = json.dumps({"ref": "main", "inputs": {"reason": "Post-merge health check failed"}}).encode()
        req = urllib.request.Request(url, data=payload, headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        }, method="POST")
        urllib.request.urlopen(req, timeout=15)
        print("[build_loop] Triggered revert.yml")
    except Exception as e:
        print(f"[build_loop] Could not trigger revert: {e}")


def run_build_loop(memory_path, workers_repo, hf_username="", codespace_repo="", dry_run=False):
    print(f"\n{'='*60}\n[build_loop] Starting 14-step build loop\n{'='*60}")

    # Step 1: Gap detection
    print("\n[Step 1] Detecting gaps ...")
    gaps = read_gaps(memory_path, threshold=3)
    if not gaps:
        print("[build_loop] No gaps found. Exiting cleanly.")
        return
    gap = gaps[0]
    print(f"[build_loop] Top gap: type={gap.gap_type} count={gap.count}")

    # Step 2: Check pause + existing mutex
    print("\n[Step 2] Checking pause/mutex ...")
    if os.path.exists(PAUSE_PATH):
        print(f"[build_loop] Paused ({PAUSE_PATH} exists). Aborting cleanly.")
        return
    if os.path.exists(MUTEX_PATH):
        print(f"[build_loop] Already building ({MUTEX_PATH} exists). Aborting.")
        return

    # Step 3: Acquire mutex
    print("\n[Step 3] Acquiring mutex ...")
    if not _acquire_mutex():
        return
    print(f"[build_loop] Mutex acquired: {MUTEX_PATH}")

    cs_name = None
    cs_start_time = None
    space_url = ""
    space_name = ""

    try:
        # Step 4: Generate spec files
        print(f"\n[Step 4] Writing spec for type={gap.gap_type} ...")
        if not hf_username:
            hf_username = os.environ.get("HF_USERNAME", "openclaw")
        timestamp = int(time.time())

        if dry_run:
            space_name = f"worker-{gap.gap_type}-{timestamp}"
            space_url = f"https://{hf_username}-{space_name}.hf.space"
            meta = {
                "gap_type": gap.gap_type, "space_name": space_name,
                "repo_id": f"{hf_username}/{space_name}", "space_url": space_url,
                "hf_username": hf_username, "timestamp": timestamp,
            }
            print(f"[build_loop] DRY RUN spec: {json.dumps(meta)}")
        else:
            result = write_spec(gap.gap_type, SPEC_DIR, hf_username, timestamp)
            meta = result["meta_data"]
            space_url = meta["space_url"]
            space_name = meta["space_name"]
        print(f"[build_loop] space_url={space_url}")

        # Step 5: Wake/create Codespace
        print("\n[Step 5] Waking Codespace ...")
        if dry_run:
            cs_name = "dry-run-cs"
            cs_start_time = time.time()
            print(f"[build_loop] DRY RUN: would wake Codespace for {codespace_repo}")
        else:
            cs_repo = codespace_repo or os.environ.get("GH_CODESPACE_REPO", "")
            if not cs_repo:
                raise ValueError("GH_CODESPACE_REPO not set")
            cs = get_or_create(cs_repo, "basicLinux32gb")
            cs_name = cs["name"]
            cs_start_time = time.time()
            print(f"[build_loop] Codespace ready: {cs_name}")

        # Step 6: Build + test in Codespace (only via gh cs ssh)
        print("\n[Step 6] Running tests in Codespace via gh cs ssh ...")
        if check_timeout(cs_start_time):
            raise RuntimeError("Codespace budget timeout before tests could run")

        if dry_run:
            print("[build_loop] DRY RUN: would run tests via gh cs ssh --command")
            test_passed = True
        else:
            # HARD RULE: only gh cs ssh, never exec on VM
            install_cmd = "pip install fastapi uvicorn httpx -q"
            rc_install = run_command(cs_name, install_cmd)
            test_cmd = "cd /workspace && python test_payloads.py 2>&1 | tail -20"
            rc_test = run_command(cs_name, test_cmd)
            test_passed = (rc_test == 0)

        if not test_passed:
            _write_memory(memory_path, f"build_failed type={gap.gap_type} reason=test_failure")
            print("[build_loop] Tests FAILED in Codespace. Aborting build.")
            if cs_name and not dry_run:
                stop_codespace(cs_name)
                cs_name = None
            return

        print("[build_loop] Tests PASSED in Codespace.")

        # Step 7: Deploy to HF Space
        print("\n[Step 7] Deploying to HF Space ...")
        if check_timeout(cs_start_time):
            raise RuntimeError("Codespace budget timeout before HF deploy")
        if not dry_run:
            deploy_space(SPEC_DIR, meta)
        else:
            print(f"[build_loop] DRY RUN: would deploy {meta['repo_id']} to HF")

        # Step 8: Stop Codespace (release core-hours)
        print("\n[Step 8] Stopping Codespace ...")
        if cs_name and not dry_run:
            stop_codespace(cs_name)
            print(f"[build_loop] Codespace {cs_name} stopped.")
        cs_name = None  # already stopped

        # Step 9: Open PR on WORKERS_REPO
        print("\n[Step 9] Opening PR ...")
        branch_name = f"feat/add-{gap.gap_type}-{timestamp}"
        if dry_run:
            pr_number = 0
            pr_url = "https://github.com/dry-run/0"
            print(f"[build_loop] DRY RUN: would open PR on {workers_repo} from {branch_name}")
        else:
            if not workers_repo:
                raise ValueError("WORKERS_REPO not set")
            ok = _gh_create_branch(workers_repo, branch_name, space_name, space_url)
            if not ok:
                raise RuntimeError("Could not create PR branch")
            pr = create_pr(
                workers_repo, branch_name,
                f"feat: add {gap.gap_type} worker ({space_name})",
                build_pr_body(meta),
            )
            pr_number = pr.get("number", 0)
            pr_url = pr.get("html_url", "")
        print(f"[build_loop] PR #{pr_number}: {pr_url}")

        # Step 10: Poll PR status (validate-pr.yml handles doctor validation)
        print(f"\n[Step 10] Polling PR #{pr_number} for up to 25 min ...")
        if dry_run:
            pr_status = "merged"
        else:
            pr_status = poll_pr_status(workers_repo, pr_number, PR_POLL_TIMEOUT)
        print(f"[build_loop] PR final status: {pr_status}")

        # Step 11a/b: Success or failure outcomes
        print(f"\n[Step 11] Handling outcome: {pr_status} ...")
        if pr_status == "merged":
            _write_memory(memory_path, f"build_success type={gap.gap_type} space_url={space_url} pr={pr_url}")
            _notify("info", f"Space deployed: type={gap.gap_type} space={space_url} PR #{pr_number}", silent=True)
            print("[build_loop] SUCCESS - space registered and live.")

            # Step 12: Post-merge health monitoring (10 min)
            print("\n[Step 12] Post-merge health monitoring for 10 min ...")
            if not dry_run:
                worker_secret = os.environ.get("WORKER_SECRET", "")
                health_deadline = time.time() + HEALTH_MONITOR_SECS
                unhealthy_streak = 0
                while time.time() < health_deadline:
                    time.sleep(60)
                    try:
                        req = urllib.request.Request(
                            f"{space_url}/health",
                            headers={"X-Worker-Token": worker_secret},
                        )
                        with urllib.request.urlopen(req, timeout=15) as r:
                            data = json.loads(r.read().decode())
                        if data.get("status") == "ok":
                            unhealthy_streak = 0
                            print(f"[build_loop] Health OK: {space_url}")
                            continue
                    except Exception as hce:
                        print(f"[build_loop] Health check error: {hce}")
                    unhealthy_streak += 1
                    print(f"[build_loop] Unhealthy streak={unhealthy_streak}")
                    if unhealthy_streak >= 2:
                        print("[build_loop] Space persistently unhealthy - triggering revert!")
                        _trigger_revert(workers_repo)
                        _notify("warn", f"Space {space_url} unhealthy post-merge. Reverting.")
                        _write_memory(memory_path, f"build_revert type={gap.gap_type} reason=post_merge_unhealthy")
                        break
            else:
                print("[build_loop] DRY RUN: skipping health monitoring")

        else:
            reason = "pr_closed" if pr_status == "closed" else "poll_timeout"
            _write_memory(memory_path, f"build_failed type={gap.gap_type} reason={reason} space_url={space_url}")
            _notify("info", f"Space validation failed. PR #{pr_number} {pr_status}. type={gap.gap_type}", silent=True)
            print(f"[build_loop] FAILED: {reason}. Space deleted by validate-pr.yml.")

    except KeyboardInterrupt:
        print("\n[build_loop] Interrupted by user.")
        _write_memory(memory_path, f"build_interrupted type={gap.gap_type}")

    except Exception as e:
        import traceback
        traceback.print_exc()
        _write_memory(memory_path, f"build_error type={gap.gap_type} error={str(e)[:300]}")
        _notify("warn", f"BUILDER error: {str(e)[:200]}")

    finally:
        # Step 13: Release mutex (always)
        print("\n[Step 13] Releasing mutex ...")
        _release_mutex()
        # Budget safety: stop Codespace if still running
        if cs_name and not dry_run:
            print(f"[build_loop] Emergency stop: {cs_name}")
            try:
                stop_codespace(cs_name)
            except Exception:
                pass

    # Step 14: Update Neon space registry
    print("\n[Step 14] Updating space registry ...")
    try:
        shared_mem = os.path.join(os.path.dirname(__file__), "..", "..", "shared", "mem_client.py")
        if os.path.exists(shared_mem) and not dry_run and space_url:
            subprocess.run([
                sys.executable, shared_mem, "register_space",
                "--type", gap.gap_type,
                "--url", space_url,
                "--name", space_name,
            ], timeout=30)
        else:
            print("[build_loop] shared/mem_client.py not available (stub pending Part 5) - skipping")
    except Exception as e:
        print(f"[build_loop] Neon registry failed (non-fatal): {e}")

    print(f"\n{'='*60}\n[build_loop] Build loop complete.\n{'='*60}\n")


def main():
    parser = argparse.ArgumentParser(description="OpenClaw BUILDER self-growing loop")
    parser.add_argument("--memory-path",
        default=os.path.expanduser("~/.openclaw/workspace-builder/MEMORY.md"),
        help="Path to MEMORY.md")
    parser.add_argument("--workers-repo", default=os.environ.get("WORKERS_REPO", ""),
        help="GitHub repo for workers (owner/repo)")
    parser.add_argument("--hf-username", default=os.environ.get("HF_USERNAME", ""))
    parser.add_argument("--codespace-repo", default=os.environ.get("GH_CODESPACE_REPO", ""))
    parser.add_argument("--dry-run", action="store_true", help="Dry run - no API calls made")
    args = parser.parse_args()

    run_build_loop(
        memory_path=args.memory_path,
        workers_repo=args.workers_repo,
        hf_username=args.hf_username,
        codespace_repo=args.codespace_repo,
        dry_run=args.dry_run,
    )


if __name__ == "__main__":
    main()
