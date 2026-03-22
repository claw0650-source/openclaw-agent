# Part 6 - OpenClaw CI/CD Workflows

4 GitHub Actions workflows + Python helpers for doctor-space integration.

## Workflows

| File | Trigger | Purpose |
|------|---------|---------|
| `deploy.yml` | push to main | SSH into VM, git pull, restart openclaw, verify running |
| `validate-pr.yml` | PR opened/sync | Extract SPACE_URL, doctor validation, auto-merge or close+delete |
| `keepalive.yml` | every 20h | Ping all 7 HF Space /health endpoints, WARN on failure |
| `revert.yml` | workflow_dispatch | git revert + redeploy |

## GitHub Actions Secrets Required

Add these to the repository's Settings > Secrets:

```
# From Part 2 (VM)
VM_HOST          - Public IP or domain of Azure VM
VM_USER          - SSH username (e.g. azureuser)
VM_SSH_KEY       - SSH private key (PEM format)
GATEWAY_TOKEN    - OPENCLAW_GATEWAY_TOKEN

# From Part 4 (HF Spaces)
DOCTOR_SPACE_URL - https://username-doctor-space.hf.space
LLM_WORKER_URL   - https://username-llm-worker.hf.space
PDF_WORKER_URL   - https://username-pdf-worker.hf.space
EMBED_WORKER_URL - https://username-embed-worker.hf.space
BROWSER_WORKER_URL - https://username-browser-worker.hf.space
CODE_SANDBOX_URL - https://username-code-sandbox.hf.space
MEDIA_WORKER_URL - https://username-media-worker.hf.space
WORKER_SECRET    - Shared secret for X-Worker-Token header
HF_TOKEN         - HuggingFace write token (for Space deletion)
HF_USERNAME      - HuggingFace username (for Space URL parsing)

# From Part 7 (Telegram)
BOT_TOKEN        - Telegram bot token
CHAT_ID          - Telegram chat ID

# GitHub
GH_PAT           - Personal access token (scopes: repo, workflow, codespace)
```

## Branch Protection Setup

In GitHub repo Settings > Branches > Add rule for `main`:

- [x] Require status checks to pass: `Doctor Space Validation`
- [x] Require branches to be up to date before merging
- [x] Restrict direct pushes (BUILDER must use PRs)

## PR Body Format (BUILDER must use exactly)

validate-pr.yml extracts SPACE_URL with this regex: `^SPACE_URL=https://`

BUILDER's PR body template:
```
## New Worker Space: {type}

This PR adds a new HF worker Space of type `{type}`.

SPACE_URL=https://{hf_username}-worker-{type}-{timestamp}.hf.space

### Gap this resolves
- gap:{type}:{count} seen in MEMORY.md

### Spec
- Endpoint: /process
- Input: {input_schema}
- Output: {output_schema}
```

## Variable Names for Downstream Parts

```
WORKERS_REPO=https://github.com/{username}/openclaw-hf-workers
DOCTOR_SPACE_URL=https://{hf_username}-doctor-space.hf.space
```
