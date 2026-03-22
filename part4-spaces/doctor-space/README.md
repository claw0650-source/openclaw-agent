---
title: Doctor Space (CI/CD Validator)
emoji: 🩺
colorFrom: red
colorTo: yellow
sdk: docker
pinned: true
license: mit
---

# Doctor Space - CI/CD Validator

Validates new HuggingFace Space deployments before auto-merge.

## 7-Test Suite

| # | Test | Max Wait | Fail Action | Severity |
|---|------|----------|-------------|----------|
| 1 | HF build complete (runtime.stage == RUNNING) | 900s | Keep PR open | 🔴 FATAL |
| 2 | Health endpoint (GET /health → 200 + {status:ok}) | 30s | Close PR + delete Space | Silent |
| 3 | Schema valid (POST minimal payload → expected output) | 60s | Close PR + delete Space | Silent |
| 4 | Error handling (POST invalid payload → 4xx not 500) | 30s | Close PR + delete Space | Silent |
| 5 | OOM safety (POST 10MB payload → Space survives) | 120s | Close PR + delete Space | Silent |
| 6 | Concurrency (3 simultaneous POST → all 200) | 60s | WARN in comment, still merge | ⚠ WARN only |
| 7 | Latency p95 (3 requests < 30s) | 3 requests | WARN only, still merge | ⚠ WARN only |

## Endpoints

### POST /validate
Run full 7-test suite against a Space.

```json
{
  "space_url": "https://username-llm-worker.hf.space",
  "spec": {
    "endpoints": [
      {"path": "/health", "method": "GET"},
      {"path": "/v1/chat/completions", "method": "POST", "test_payload": {"messages": [{"role": "user", "content": "hi"}]}}
    ]
  },
  "pr_number": 42,
  "github_repo": "username/openclaw-hf-workers"
}
```

Response:
```json
{
  "passed": true,
  "tests": [
    {"id": 1, "name": "HF build complete", "result": "PASS", "detail": "runtime.stage == RUNNING"},
    {"id": 2, "name": "Health endpoint", "result": "PASS", "detail": "Health check passed"},
    ...
  ],
  "summary": {"passed": 5, "failed": 0, "warnings": 0},
  "timestamp": "2026-03-22T02:00:00Z"
}
```

### POST /revert-trigger
Trigger a revert commit on the GitHub repo.

```json
{
  "github_repo": "username/openclaw-hf-workers",
  "reason": "Space unhealthy after deploy"
}
```

Response:
```json
{
  "commit_sha": "abc123...",
  "repo": "username/openclaw-hf-workers",
  "reason": "Space unhealthy after deploy"
}
```

### GET /health
Health check (requires auth).

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

## Environment Variables (HF Space Secrets)

- `WORKER_SECRET` - Shared authentication token
- `GITHUB_PAT` - GitHub Personal Access Token (repo + workflow scopes)
- `BOT_TOKEN` - Telegram bot token (for notifications)
- `CHAT_ID` - Telegram chat ID (for notifications)

## Libraries

- httpx - Async HTTP client
- huggingface_hub - HF API for polling runtime status
- requests - GitHub API calls

## Build Time

~1-2 minutes

## RAM Usage

~200MB typical

## Notes

- **pinned: true** - This Space must be always-warm for GitHub Actions to poll
- GitHub Actions pings /health every 20h to prevent HF sleep
- Test 1 (build complete) is FATAL - stops all further testing
- Tests 6-7 are WARN only - don't block merge
