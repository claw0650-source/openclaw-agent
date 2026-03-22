#!/usr/bin/env python3
"""
doctor_client.py - Called from validate-pr.yml to run doctor-space validation.

POSTs to DOCTOR_SPACE_URL/validate with space_url + pr_number + github_repo.
Polls for response (doctor runs 7 tests; Test 1 alone can take up to 15min).
Writes result JSON to --output-file.

Result JSON schema:
{
  "passed": bool,
  "summary": str,
  "table": str (markdown),
  "tests": [{"name": str, "passed": bool, "detail": str}]
}
"""

import argparse
import json
import os
import sys
import time
import urllib.request
import urllib.error


def post_json(url: str, payload: dict, token: str, timeout: int = 30) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Worker-Token": token,
            "Authorization": f"Bearer {token}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def build_table(tests: list) -> str:
    """Build a markdown table from test results."""
    lines = [
        "| # | Test | Result | Detail |",
        "|---|------|--------|--------|",
    ]
    for i, t in enumerate(tests, 1):
        icon = "â" if t.get("passed") else "â"
        name = t.get("name", f"Test {i}")
        detail = t.get("detail", "").replace("\n", " ")[:120]
        lines.append(f"| {i} | {name} | {icon} | {detail} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="OpenClaw doctor validation client")
    parser.add_argument("--doctor-url", required=True, help="DOCTOR_SPACE_URL base URL")
    parser.add_argument("--space-url", required=True, help="HF Space URL to validate")
    parser.add_argument("--pr-number", required=True, help="PR number")
    parser.add_argument("--github-repo", required=True, help="GitHub repo (owner/repo)")
    parser.add_argument("--output-file", required=True, help="Path to write result JSON")
    parser.add_argument("--max-wait", type=int, default=1200, help="Max wait seconds (default 1200 = 20min)")
    args = parser.parse_args()

    worker_secret = os.environ.get("WORKER_SECRET", "")
    doctor_url = args.doctor_url.rstrip("/")
    validate_url = f"{doctor_url}/validate"

    payload = {
        "space_url": args.space_url,
        "pr_number": int(args.pr_number),
        "github_repo": args.github_repo,
    }

    print(f"[doctor_client] POSTing to {validate_url}")
    print(f"[doctor_client] Payload: {json.dumps(payload)}")

    # POST validate request
    try:
        result = post_json(validate_url, payload, worker_secret, timeout=60)
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:500]
        print(f"[doctor_client] HTTP error {e.code}: {body}", file=sys.stderr)
        # Doctor may return 202 (accepted) and process async - handle that
        if e.code == 202:
            print("[doctor_client] Doctor accepted async job, will poll for result")
            result = {"job_id": None, "polling": True}
        else:
            result = {
                "passed": False,
                "summary": f"Doctor returned HTTP {e.code}: {body[:200]}",
                "tests": [],
                "table": f"Doctor returned HTTP {e.code}",
            }
            _write_result(result, args.output_file)
            return

    except Exception as e:
        print(f"[doctor_client] Connection error: {e}", file=sys.stderr)
        result = {
            "passed": False,
            "summary": f"Could not connect to doctor: {e}",
            "tests": [],
            "table": "Connection to doctor-space failed",
        }
        _write_result(result, args.output_file)
        return

    # If doctor returns synchronous result
    if "passed" in result:
        _finalize(result, args.output_file)
        return

    # Poll for async result (doctor may return {"job_id": "...", "status": "running"})
    job_id = result.get("job_id") or result.get("id", "")
    poll_url = f"{doctor_url}/result/{job_id}" if job_id else f"{doctor_url}/status"

    deadline = time.time() + args.max_wait
    poll_interval = 10
    print(f"[doctor_client] Polling {poll_url} for up to {args.max_wait}s ...")

    while time.time() < deadline:
        time.sleep(poll_interval)
        poll_interval = min(poll_interval + 5, 30)  # back off up to 30s
        try:
            status = post_json(poll_url, {"job_id": job_id}, worker_secret, timeout=30)
        except Exception as e:
            print(f"[doctor_client] Poll error: {e}")
            continue

        print(f"[doctor_client] Poll response: {json.dumps(status)[:200]}")
        stage = status.get("status", status.get("stage", ""))

        if stage in ("complete", "done", "finished") or "passed" in status:
            _finalize(status, args.output_file)
            return

        if stage in ("error", "failed"):
            status["passed"] = False
            _finalize(status, args.output_file)
            return

    # Timeout
    timeout_result = {
        "passed": False,
        "summary": f"Doctor validation timed out after {args.max_wait}s",
        "tests": [],
        "table": f"Timed out after {args.max_wait}s waiting for doctor response",
    }
    _write_result(timeout_result, args.output_file)
    print("[doctor_client] TIMEOUT", file=sys.stderr)


def _finalize(result: dict, output_file: str):
    if "table" not in result and "tests" in result:
        result["table"] = build_table(result["tests"])
    if "summary" not in result:
        passed = result.get("passed", False)
        tests = result.get("tests", [])
        failed = [t["name"] for t in tests if not t.get("passed")]
        result["summary"] = (
            f"All {len(tests)} tests passed."
            if passed
            else f"Failed: {', '.join(failed) or 'unknown'}"
        )
    _write_result(result, output_file)


def _write_result(result: dict, output_file: str):
    with open(output_file, "w") as f:
        json.dump(result, f, indent=2)
    passed = result.get("passed", False)
    print(f"[doctor_client] Result written to {output_file}. Passed={passed}")
    print(f"[doctor_client] Summary: {result.get('summary', '')}")
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
