# GitHub Actions Workflows

This directory contains GitHub Actions workflow files for the OpenClaw project.

## Active Workflows

### keepalive-spaces.yml

**Purpose:** Pings all 7 HuggingFace Spaces every 20 hours to prevent them from going to sleep.

**When to enable:** Enable this workflow AFTER you have deployed all 7 HF Spaces and set the required secrets.

**Required secrets** (set in GitHub repo Settings → Secrets and variables → Actions):

| Secret | Description | Example |
|--------|-------------|---------|
| `WORKER_SECRET` | Shared auth token for all Spaces | `mysecrettoken123` |
| `LLM_WORKER_URL` | LLM worker Space URL | `https://username-llm-worker.hf.space` |
| `PDF_WORKER_URL` | PDF worker Space URL | `https://username-pdf-worker.hf.space` |
| `EMBED_WORKER_URL` | Embed worker Space URL | `https://username-embed-worker.hf.space` |
| `BROWSER_WORKER_URL` | Browser worker Space URL | `https://username-browser-worker.hf.space` |
| `CODE_SANDBOX_URL` | Code sandbox Space URL | `https://username-code-sandbox.hf.space` |
| `MEDIA_WORKER_URL` | Media worker Space URL | `https://username-media-worker.hf.space` |
| `DOCTOR_SPACE_URL` | Doctor Space URL | `https://username-doctor-space.hf.space` |

**Schedule:** `0 */20 * * *` (every 20 hours)

**Manual trigger:** Yes — go to Actions → "Keepalive HF Spaces" → "Run workflow"

**Behavior:**
- Pings each Space's `/health` endpoint with `X-Worker-Token` header
- Prints PASS/FAIL per Space
- Does NOT fail the workflow if Spaces don't respond (they may be waking up)
- Prints summary: "Keepalive complete: X/7 responded"

---

## Placeholder Workflows (Part 6 — Not Yet Built)

The following workflows will be created in Part 6 (Doctor Space + CI/CD):

### deploy.yml (TODO: Part 6)

**Trigger:** `push` to `main` branch

**Purpose:** SSH to Azure VM, pull latest code, restart OpenClaw gateway.

**Steps:**
1. SSH to VM via `appleboy/ssh-action`
2. `cd ~/.openclaw && git pull`
3. `systemctl restart openclaw`
4. Verify gateway is running
5. Send Telegram notification

---

### validate-pr.yml (TODO: Part 6)

**Trigger:** `pull_request` opened/updated

**Purpose:** Call doctor-space `/validate` endpoint, auto-merge or close PR.

**Steps:**
1. Extract Space URL from PR body
2. POST to `DOCTOR_SPACE_URL/validate`
3. Poll for verdict (may take up to 20 min)
4. If pass: `gh pr merge --squash --auto`
5. If fail: close PR + delete HF Space
6. Post verdict as PR comment

---

### revert.yml (TODO: Part 6)

**Trigger:** `workflow_dispatch` (manual) or doctor-space trigger

**Purpose:** Revert last deploy and redeploy previous version.

**Steps:**
1. `git revert HEAD~1`
2. Push to main (triggers deploy.yml)
3. Send Telegram notification

---

## Setting Up Secrets

1. Go to your GitHub repo
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret**
4. Add each secret from the table above
5. Click **Add secret**

**Important:** Never commit secrets to the repository. Always use GitHub Secrets.

---

## Troubleshooting

### Workflow not running on schedule

- Check that the workflow file is in `.github/workflows/`
- Verify cron syntax at [crontab.guru](https://crontab.guru)
- Check GitHub Actions is not disabled for the repo

### Spaces not responding

- Spaces may be in "BUILDING" state — wait 5-10 minutes after deploy
- Verify `WORKER_SECRET` matches what's set in HF Space Secrets
- Check HF Space logs for errors

### Manual trigger not working

- Ensure you have write access to the repo
- Check that the workflow file has valid YAML syntax
- Try running `yamllint` on the workflow file
