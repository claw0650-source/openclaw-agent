#!/usr/bin/env python3
"""
delete_hf_space.py - Delete a HuggingFace Space repo.
Usage: python3 delete_hf_space.py <space_url>
Reads HF_TOKEN from environment.
"""
import os
import re
import sys


def url_to_repo_id(space_url: str) -> str:
    """
    Convert HF Space URL to repo_id.
    Format: https://username-spacename.hf.space -> username/spacename
    Note: HF URL format uses hyphens between username and space name.
    The space name itself may contain hyphens.
    We rely on HF_USERNAME env var to disambiguate if available.
    """
    space_url = space_url.rstrip("/")
    # Standard HF spaces URL: https://{username}-{space-name}.hf.space
    m = re.match(r"https://(.+)\.hf\.space$", space_url)
    if not m:
        raise ValueError(f"Cannot parse HF Space URL: {space_url}")

    slug = m.group(1)  # e.g. "myuser-worker-echo-1234567890"
    hf_username = os.environ.get("HF_USERNAME", "")

    if hf_username and slug.startswith(hf_username + "-"):
        space_name = slug[len(hf_username) + 1:]
        return f"{hf_username}/{space_name}"

    # Fallback: split on first hyphen
    parts = slug.split("-", 1)
    if len(parts) == 2:
        return f"{parts[0]}/{parts[1]}"

    raise ValueError(f"Cannot determine username/spacename from slug: {slug}")


def main():
    if len(sys.argv) < 2:
        print("Usage: delete_hf_space.py <space_url>")
        sys.exit(1)

    space_url = sys.argv[1]
    hf_token = os.environ.get("HF_TOKEN", "")

    if not hf_token:
        print("[delete_hf_space] HF_TOKEN not set - skipping Space deletion")
        sys.exit(0)

    if not space_url or not space_url.startswith("https://"):
        print(f"[delete_hf_space] Invalid space_url: {space_url!r} - skipping")
        sys.exit(0)

    try:
        repo_id = url_to_repo_id(space_url)
    except ValueError as e:
        print(f"[delete_hf_space] {e} - skipping deletion")
        sys.exit(0)

    print(f"[delete_hf_space] Deleting HF Space: {repo_id}")

    try:
        from huggingface_hub import HfApi
        api = HfApi(token=hf_token)
        api.delete_repo(repo_id=repo_id, repo_type="space")
        print(f"[delete_hf_space] Deleted: {repo_id}")
    except Exception as e:
        print(f"[delete_hf_space] Warning: Could not delete {repo_id}: {e}")
        # Don't fail workflow on cleanup error
        sys.exit(0)


if __name__ == "__main__":
    main()
