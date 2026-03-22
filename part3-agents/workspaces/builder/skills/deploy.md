# Skill: Deploy (BUILDER)

Ship HF Spaces and GitHub PRs with **doctor** gating. This skill covers the BUILDER path: Codespace build → HF publish → PR → CI.

## Preconditions

- `/tmp/builder_paused` absent.
- `/tmp/builder_building` mutex available.
- `HF_TOKEN`, `GH_PAT`, and worker secrets present in env—not in repo files.

## Codespace

- Create or resume via GitHub API / `gh` per runbook.
- **Only** `gh cs ssh` for commands—no direct VM exec.
- Stop Codespace after Docker build to save hours.

## Hugging Face

- Naming: `{username}/worker-{type}-{unix_ts}`.
- Upload `app.py`, `Dockerfile`, `requirements.txt`, README header.
- Poll runtime until `RUNNING` before handing to doctor.

## Pull request

Body must include **`SPACE_URL=https://...hf.space`** as its own line for Actions parsers.

## Doctor

- Wait for CI verdict; do not merge manually.
- On fail: capture failing test id; delete Space if policy requires.

## Telegram

Notify INFO on success (silent if template says so); WARN on flaky latency.

## Rollback

If post-merge health fails, trigger revert workflow per Part 6—BUILDER does not force-push.

## Security

WORKER_SECRET never logged; rotate monthly reminder in PR description if due.

This skill keeps deploys boring and repeatable.

## Checklists

**Before PR**: `docker build` OK locally in Codespace; `pytest` passes; `GET /health` returns JSON; `POST` happy path returns expected schema.

**After merge**: watch `/health` for 10 minutes; if unhealthy, follow revert playbook—do not patch production directly from chat.

## Observability

Space logs in HF UI are your first stop; correlate with GitHub Actions timestamps. Include short log excerpts in PR comments only when they help reviewers—never leak secrets.

## Timeboxing

If Codespace approaches **30 minutes** wall time, stop gracefully per budget rule: write timeout note to MEMORY, stop machine, notify NEXUS.

## Multi-Region

Keep artifacts in the repo’s expected region; don’t mix EU/US data paths unless explicitly allowed.

## Dependencies

Pin `requirements.txt` with `==` for reproducibility; rebuild Docker when bumping.

## Coordination with doctor

When doctor fails on concurrency or latency, decide whether to retry build (if infra) or redesign (if algorithmic)—do not “merge anyway.”

