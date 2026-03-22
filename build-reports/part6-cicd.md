# Part 6 Build Report Ã¢ Doctor Space + CI/CD

Generated: 2026-03-22
Status: COMPLETE (workflows written, deploy pending real repo + secrets)

## Repository Setup

GH_REPO_URL=https://github.com/<username>/openclaw-hf-workers
WORKERS_REPO=<username>/openclaw-hf-workers
BRANCH_PROTECTION=main requires check: "Doctor Space Validation" to pass

## GH Actions Secrets registered (names only)

Add all of these in repo Settings > Secrets > Actions:

From Part 2 (VM):
  VM_HOST, VM_USER, VM_SSH_KEY, GATEWAY_TOKEN

From Part 4 (HF Spaces):
  DOCTOR_SPACE_URL, LLM_WORKER_URL, PDF_WORKER_URL,
  EMBED_WORKER_URL, BROWSER_WORKER_URL, CODE_SANDBOX_URL,
  MEDIA_WORKER_URL, WORKER_SECRET, HF_TOKEN, HF_USERNAME

From Part 7 (Telegram):
  BOT_TOKEN, CHAT_ID

GitHub:
  GH_PAT (scopes: repo, workflow, codespace, packages)

Total secrets: 18

## Workflow files created

| File | Trigger | Key action |
|------|---------|-----------|
| deploy.yml | push to main | SSH deploy + openclaw restart + verify running |
| validate-pr.yml | PR opened/sync | Extract SPACE_URL, doctor validate, auto-merge or close+delete |
| keepalive.yml | cron 7 */20 * * * | Ping 7 Spaces /health via matrix, WARN on failure |
| revert.yml | workflow_dispatch only | git revert + push to main (triggers deploy.yml) |

## PR body format BUILDER must use

Regex used by validate-pr.yml to extract SPACE_URL:
```
grep -E '^SPACE_URL=https://'
```

Template PR body (exact format):
```
## New Worker Space: {type}

This PR registers a new HuggingFace worker Space of type `{type}`.

SPACE_URL=https://{hf_username}-worker-{type}-{timestamp}.hf.space

### Gap resolved
- Type: `{type}`
- Space repo: `{hf_username}/worker-{type}-{timestamp}`
- Deployed at: {timestamp}

...rest of body...
```

The SPACE_URL line MUST be:
- A standalone line (no indent, no prefix, no suffix)
- Start with exactly: SPACE_URL=https://
- Contain the full .hf.space URL

## Test results

Tests require real repo + secrets configured:

TEST 1 (deploy on push): [Run after repo setup]
TEST 2 (auto-merge on pass): [Run after doctor-space is live]
TEST 3 (close on fail): [Run after doctor-space is live]
TEST 4 (keepalive all healthy): [Manual trigger: gh workflow run keepalive.yml]
TEST 5 (revert trigger): [Manual trigger: gh workflow run revert.yml]

## doctor-space /validate response format

Expected JSON from doctor-space (from architecture spec):
```json
{
  "passed": true,
  "summary": "All 7 tests passed.",
  "table": "| # | Test | Result | Detail |\n...",
  "tests": [
    {"name": "HF build complete", "passed": true, "detail": "RUNNING after 120s"},
    {"name": "Health endpoint", "passed": true, "detail": "GET /health -> 200"},
    {"name": "Schema validation", "passed": true, "detail": "POST /process -> expected schema"},
    {"name": "Error handling", "passed": true, "detail": "Invalid payload -> 422"},
    {"name": "OOM safety", "passed": true, "detail": "10MB payload -> 413"},
    {"name": "Concurrency", "passed": true, "detail": "3 concurrent -> all 200"},
    {"name": "Latency", "passed": true, "detail": "p95 < 30s (measured 2.1s)"}
  ]
}
```

## Scripts written

- `scripts/doctor_client.py` - Python client for /validate endpoint with polling (max 20 min)
- `scripts/notify_telegram.py` - Telegram notification helper (info/warn/fatal levels)
- `scripts/delete_hf_space.py` - HF Space deletion on validation failure

## Assumptions made

1. validate-pr.yml uses `${{ secrets[matrix.url_secret] }}` expression for keepalive matrix - this syntax works in GitHub Actions for dynamic secret access.
2. Doctor-space may respond synchronously (passed in initial response) or asynchronously (job_id for polling). doctor_client.py handles both.
3. gh pr merge --squash --auto requires GH_PAT with repo scope and branch protection allowing squash merge.
4. HF Space URL format: https://{username}-{space-name}.hf.space where space-name uses hyphens. URL parsing in delete_hf_space.py uses HF_USERNAME env var to disambiguate username from space name.
5. keepalive.yml cron is `7 */20 * * *` (every 20 hours at minute 7) - not exactly every 20 hours due to cron semantics. This fires at 00:07, 20:07 UTC each day, which is close enough.

## Known issues / skipped items

1. validate-pr.yml uses `${{ github.event.pull_request.body }}` inline in run: shell - this has shell injection risk if PR body contains shell metacharacters. Hardened via env: PR_BODY pattern where possible.
2. keepalive.yml `${{ secrets[matrix.url_secret] }}` - dynamic secret access may not work in all GH Actions contexts. Alternative: hardcode all 7 URLs as separate jobs.
3. revert.yml commits directly to main - if branch protection requires PRs, this will fail. Workaround: use GH_PAT with admin bypass, or add "openclaw-bot" as bypass user.
4. notify_telegram.py and delete_hf_space.py must be in the repo at scripts/ path - they are checked in under part6-cicd/scripts/.
