#!/usr/bin/env python3
"""
codespace_manager.py - GitHub Codespace lifecycle management via REST API.

BUILDER never runs exec directly on the VM - only gh cs ssh --command.
Budget protection: force-stop if Codespace elapsed > 1800s (30 min).

Env vars:
  GH_TOKEN or GITHUB_TOKEN  - GitHub PAT with codespace scope
  GH_CODESPACE_REPO         - Repo to create Codespace from (owner/repo)
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error


GH_API = "https://api.github.com"
MAX_CODESPACE_SECONDS = 1800  # 30 min budget protection
POLL_AVAILABLE_TIMEOUT = 90   # seconds to wait for Codespace to become Available


def _gh_token() -> str:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise EnvironmentError("GH_TOKEN or GITHUB_TOKEN environment variable not set")
    return token


def _request(method: str, path: str, payload: dict = None, timeout: int = 30) -> dict:
    token = _gh_token()
    url = f"{GH_API}{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
        method=method,
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def list_codespaces() -> list:
    resp = _request("GET", "/user/codespaces")
    return resp.get("codespaces", [])


def create_codespace(repo: str, machine_type: str = "basicLinux32gb") -> dict:
    """Create a new Codespace for the given repo."""
    owner, repo_name = repo.split("/", 1)
    payload = {
        "ref": "main",
        "machine": machine_type,
        "devcontainer_path": None,
    }
    resp = _request("POST", f"/repos/{owner}/{repo_name}/codespaces", payload)
    print(f"[codespace_manager] Created Codespace: {resp.get('name')} state={resp.get('state')}")
    return resp


def start_codespace(name: str) -> dict:
    """Start a stopped Codespace."""
    resp = _request("POST", f"/user/codespaces/{name}/start")
    print(f"[codespace_manager] Starting Codespace: {name} state={resp.get('state')}")
    return resp


def stop_codespace(name: str) -> dict:
    """Stop a running Codespace to reclaim core-hours."""
    try:
        resp = _request("POST", f"/user/codespaces/{name}/stop")
        print(f"[codespace_manager] Stopped Codespace: {name}")
        return resp
    except Exception as e:
        print(f"[codespace_manager] Warning: could not stop {name}: {e}")
        return {}


def get_codespace(name: str) -> dict:
    return _request("GET", f"/user/codespaces/{name}")


def poll_until_available(name: str, timeout: int = POLL_AVAILABLE_TIMEOUT) -> bool:
    """Poll until Codespace state == 'Available' or timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        cs = get_codespace(name)
        state = cs.get("state", "")
        print(f"[codespace_manager] {name} state={state}")
        if state == "Available":
            return True
        if state in ("Deleted", "Failed"):
            print(f"[codespace_manager] Codespace entered terminal state: {state}")
            return False
        time.sleep(5)
    print(f"[codespace_manager] Timeout waiting for {name} to become Available")
    return False


def get_or_create(repo: str, machine_type: str = "basicLinux32gb") -> dict:
    """Return an existing Available/Stopped Codespace or create a new one."""
    existing = list_codespaces()
    for cs in existing:
        if cs.get("repository", {}).get("full_name", "") == repo:
            state = cs.get("state", "")
            name = cs["name"]
            print(f"[codespace_manager] Found existing Codespace {name} state={state}")
            if state == "Available":
                return cs
            if state in ("Shutdown", "Stopped"):
                start_codespace(name)
                available = poll_until_available(name)
                if available:
                    return get_codespace(name)
            break

    # Create new
    print(f"[codespace_manager] Creating new Codespace for {repo}")
    cs = create_codespace(repo, machine_type)
    name = cs["name"]
    available = poll_until_available(name)
    if not available:
        raise RuntimeError(f"Codespace {name} did not become Available within {POLL_AVAILABLE_TIMEOUT}s")
    return get_codespace(name)


def run_command(name: str, command: str) -> int:
    """
    Execute a command in the Codespace via gh cs ssh.
    BUILDER must never run exec on the VM directly - only Codespace SSH.
    Returns exit code.
    """
    import subprocess
    cmd = ["gh", "cs", "ssh", "-c", name, "--", command]
    print(f"[codespace_manager] Running: {' '.join(cmd[:5])} ...")
    result = subprocess.run(cmd, capture_output=False)
    return result.returncode


def check_timeout(start_time: float) -> bool:
    """Return True if elapsed > 1800s (budget protection)."""
    elapsed = time.time() - start_time
    if elapsed > MAX_CODESPACE_SECONDS:
        print(f"[codespace_manager] Budget timeout: {elapsed:.0f}s > {MAX_CODESPACE_SECONDS}s")
        return True
    return False


def main():
    parser = argparse.ArgumentParser(description="Manage GitHub Codespaces")
    parser.add_argument("--action", choices=["create", "start", "stop", "status", "get-or-create"],
                        required=True)
    parser.add_argument("--repo", default=os.environ.get("GH_CODESPACE_REPO", ""),
                        help="GitHub repo (owner/repo)")
    parser.add_argument("--name", default="", help="Codespace name (for start/stop/status)")
    parser.add_argument("--machine", default="basicLinux32gb", help="Machine type")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done, no API calls")
    args = parser.parse_args()

    if args.dry_run:
        print(f"[codespace_manager] DRY RUN: action={args.action} repo={args.repo} machine={args.machine}")
        print(f"[codespace_manager] Would call: POST {GH_API}/repos/{args.repo}/codespaces")
        print(f"[codespace_manager] Payload: {{ref: main, machine: {args.machine}}}")
        return

    if args.action == "create":
        cs = create_codespace(args.repo, args.machine)
        print(json.dumps({"name": cs["name"], "state": cs["state"]}, indent=2))

    elif args.action == "get-or-create":
        cs = get_or_create(args.repo, args.machine)
        print(json.dumps({"name": cs["name"], "state": cs["state"]}, indent=2))

    elif args.action == "start":
        cs = start_codespace(args.name)
        print(json.dumps({"name": cs["name"], "state": cs["state"]}, indent=2))

    elif args.action == "stop":
        stop_codespace(args.name)

    elif args.action == "status":
        cs = get_codespace(args.name)
        print(json.dumps({"name": cs["name"], "state": cs["state"]}, indent=2))


if __name__ == "__main__":
    main()
