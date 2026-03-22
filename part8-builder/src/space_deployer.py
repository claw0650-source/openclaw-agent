#!/usr/bin/env python3
"""
space_deployer.py - Deploy spec files to a new HuggingFace Space.

Space naming rule (HARD): {HF_USERNAME}/worker-{type}-{int(time.time())}
- create_repo() with repo_type="space"
- upload_file() for app.py, Dockerfile, requirements.txt
- HF builds automatically after upload

Env vars:
  HF_TOKEN      - HuggingFace write token
  HF_USERNAME   - HuggingFace username
"""

import argparse
import json
import os
import sys
import time


def deploy_space(spec_dir: str, meta: dict) -> dict:
    """
    Upload all spec files to a new HF Space.
    meta must contain: repo_id, space_url, gap_type
    Returns dict with space_url and repo_id.
    """
    hf_token = os.environ.get("HF_TOKEN", "")
    if not hf_token:
        raise EnvironmentError("HF_TOKEN environment variable not set")

    try:
        from huggingface_hub import HfApi
    except ImportError:
        raise ImportError("huggingface_hub not installed. Run: pip install huggingface_hub")

    api = HfApi(token=hf_token)
    repo_id = meta["repo_id"]
    space_url = meta["space_url"]

    print(f"[space_deployer] Creating HF Space: {repo_id}")
    try:
        api.create_repo(
            repo_id=repo_id,
            repo_type="space",
            space_sdk="docker",
            private=False,
            exist_ok=False,
        )
        print(f"[space_deployer] Space created: {repo_id}")
    except Exception as e:
        if "already exists" in str(e).lower() or "409" in str(e):
            print(f"[space_deployer] Space already exists: {repo_id} - proceeding with upload")
        else:
            raise

    # Upload files
    files_to_upload = ["app.py", "Dockerfile", "requirements.txt"]
    for fname in files_to_upload:
        fpath = os.path.join(spec_dir, fname)
        if not os.path.exists(fpath):
            print(f"[space_deployer] Warning: {fname} not found in {spec_dir}, skipping")
            continue
        print(f"[space_deployer] Uploading {fname} ...")
        api.upload_file(
            path_or_fileobj=fpath,
            path_in_repo=fname,
            repo_id=repo_id,
            repo_type="space",
            commit_message=f"Add {fname} for {meta['gap_type']} worker",
        )
        print(f"[space_deployer] Uploaded: {fname}")

    print(f"[space_deployer] Space deploy complete: {space_url}")
    print(f"[space_deployer] HF will now build the Docker image. Poll /health to verify.")

    return {"repo_id": repo_id, "space_url": space_url}


def poll_space_running(space_url: str, timeout: int = 900) -> bool:
    """
    Poll HF API until Space runtime.stage == RUNNING (max 15 min default).
    """
    import urllib.request
    import urllib.error

    hf_token = os.environ.get("HF_TOKEN", "")
    # Extract repo_id from URL: https://user-name.hf.space -> user/name
    import re
    m = re.match(r"https://([^-]+)-(.+)\.hf\.space$", space_url.rstrip("/"))
    if not m:
        print(f"[space_deployer] Cannot parse space_url for polling: {space_url}")
        return False

    hf_username = os.environ.get("HF_USERNAME", m.group(1))
    space_name = space_url.rstrip("/").split("//")[1].replace(f"{hf_username}-", "", 1).replace(".hf.space", "")
    repo_id = f"{hf_username}/{space_name}"

    api_url = f"https://huggingface.co/api/spaces/{repo_id}/runtime"
    deadline = time.time() + timeout
    poll_interval = 15

    print(f"[space_deployer] Polling {api_url} for RUNNING state ...")
    while time.time() < deadline:
        try:
            headers = {"Authorization": f"Bearer {hf_token}"} if hf_token else {}
            req = urllib.request.Request(api_url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
            stage = data.get("stage", data.get("runtime", {}).get("stage", ""))
            print(f"[space_deployer] Space stage={stage}")
            if stage == "RUNNING":
                return True
            if stage in ("BUILD_ERROR", "CONFIG_ERROR", "RUNTIME_ERROR"):
                print(f"[space_deployer] Space entered error state: {stage}")
                return False
        except Exception as e:
            print(f"[space_deployer] Poll error: {e}")
        time.sleep(poll_interval)
        poll_interval = min(poll_interval + 10, 60)

    print(f"[space_deployer] Timeout waiting for Space to reach RUNNING after {timeout}s")
    return False


def main():
    parser = argparse.ArgumentParser(description="Deploy spec files to HF Space")
    parser.add_argument("--spec-dir", required=True, help="Directory with app.py, Dockerfile, requirements.txt")
    parser.add_argument("--meta", default="", help="Path to meta.json (from spec_writer)")
    parser.add_argument("--poll", action="store_true", help="Poll until Space is RUNNING")
    args = parser.parse_args()

    meta_path = args.meta or os.path.join(args.spec_dir, "meta.json")
    if not os.path.exists(meta_path):
        print(f"[space_deployer] ERROR: meta.json not found at {meta_path}", file=sys.stderr)
        sys.exit(1)

    with open(meta_path) as f:
        meta = json.load(f)

    result = deploy_space(args.spec_dir, meta)

    if args.poll:
        running = poll_space_running(result["space_url"])
        result["running"] = running
        if not running:
            print("[space_deployer] Space did not reach RUNNING state", file=sys.stderr)
            sys.exit(1)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
