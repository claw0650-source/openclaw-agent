# Part 8 - OpenClaw BUILDER Self-Growing Loop

14-step orchestrator that autonomously detects capability gaps, builds new HF worker Spaces, and deploys them through the CI/CD pipeline.

## How It Works

```
MEMORY.md gap:type:3+ -> spec files -> Codespace build+test -> HF Space deploy -> PR -> doctor validates -> auto-merge
```

## Files

| File | Purpose |
|------|---------|
| `src/gap_detector.py` | Reads MEMORY.md for `gap:{type}:{count}` lines |
| `src/spec_writer.py` | Generates app.py + Dockerfile + requirements.txt |
| `src/codespace_manager.py` | GitHub Codespace lifecycle via REST API |
| `src/space_deployer.py` | HF Hub create_repo + upload_file |
| `src/pr_manager.py` | Opens PR with embedded SPACE_URL line |
| `src/build_loop.py` | 14-step orchestrator |
| `templates/fastapi_base/` | FastAPI base template with {{PLACEHOLDER}} substitution |
| `templates/llama_cpp/` | LLM-serving variant |
| `scripts/test-build-loop.sh` | End-to-end test suite |

## Space Naming (HARD RULE)

```
{HF_USERNAME}/worker-{type}-{int(time.time())}
```
Example: `myuser/worker-echo-worker-1711234567`

## PR Body Format

validate-pr.yml requires this standalone line:
```
SPACE_URL=https://myuser-worker-echo-worker-1711234567.hf.space
```

## MEMORY.md Gap Format

```
gap:echo-worker:4
gap:pdf-worker:3
```
Threshold: count >= 3 triggers a build.

## Mutex / Safety Paths

| Path | Purpose |
|------|---------|
| `/tmp/builder_building` | Mutex: set at Step 3, cleared at Step 13 |
| `/tmp/builder_paused` | Pause flag: `touch /tmp/builder_paused` to halt BUILDER |

## Environment Variables Required

```
GH_TOKEN              - GitHub PAT (codespace + repo + workflow scopes)
HF_TOKEN              - HuggingFace write token
HF_USERNAME           - HuggingFace username
WORKERS_REPO          - owner/repo for workers repo
GH_CODESPACE_REPO     - owner/repo used to create Codespace
WORKER_SECRET         - Shared secret for X-Worker-Token health checks
```

## Run

```bash
# Single dry-run (no API calls)
python3 src/build_loop.py --dry-run

# With real credentials
python3 src/build_loop.py \
  --memory-path ~/.openclaw/workspace-builder/MEMORY.md \
  --workers-repo myorg/openclaw-hf-workers

# Test suite
bash scripts/test-build-loop.sh --dry-run
```

## 14-Step Sequence

| Step | What happens |
|------|-------------|
| 1 | gap_detector.py - find gap with count >= 3 |
| 2 | Check /tmp/builder_paused + /tmp/builder_building |
| 3 | Set /tmp/builder_building mutex |
| 4 | spec_writer.py - generate app.py + Dockerfile + requirements.txt |
| 5 | codespace_manager.py - wake/create Codespace (poll Available, 90s timeout) |
| 6 | gh cs ssh --command: install deps + run tests |
| 7 | space_deployer.py - create HF repo + upload files |
| 8 | stop_codespace - return core-hours to monthly budget |
| 9 | pr_manager.py - open PR with SPACE_URL=... in body |
| 10 | Poll PR status (validate-pr.yml handles doctor - wait up to 25 min) |
| 11a | PR merged: write success to MEMORY.md + notify_info |
| 11b | PR closed: write failure to MEMORY.md + notify_info silent |
| 12 | Monitor new Space /health every 60s for 10 min (post-merge only) |
| 13 | Release /tmp/builder_building mutex |
| 14 | mem_client.register_space() - update Neon space_registry |
