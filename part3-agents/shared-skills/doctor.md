# Skill: Doctor integration (NEXUS)

**Doctor** (HF Space + CI) validates new worker Spaces. NEXUS uses this skill when coordinating BUILDER outcomes or interpreting CI health for operators.

## Concepts

- Doctor runs a **fixed seven-test suite**—custom tests are out of scope.
- A **pass** allows merge automation; a **fail** should close the PR and delete the Space per runbooks.

## What NEXUS does

- Track **PR URL**, **Space URL**, and **verdict JSON** references when operators ask for status.
- Never re-interpret doctor failures as successes—quote the failing test id.
- If doctor is unreachable, classify as **infra incident** and notify WARN.

## What NEXUS does not do

- Re-run doctor locally (BUILDER/CI owns execution).
- Ask CODER to “fix doctor”—escalate to BUILDER with logs.

## Useful prompts to specialists

- To BUILDER: “Attach doctor transcript snippet + failing test name + payload hash.”
- To RESEARCHER: “Find doctor-space API contract in docs repo section X.”

Keep this skill short in actual runs—invoke only when doctor state blocks routing.

## Reading verdict JSON

Expect a structure with `passed: boolean` and `tests: [{ id, name, result, detail }]`. When summarizing for humans, list **failed** tests first with `detail` truncated to 240 chars. If `passed` is true but warnings exist, still surface warnings under WARN severity.

## Interactions with GitHub Actions

CI may merge PRs automatically after pass—**do not** manually approve merges from NEXUS unless the operator explicitly commands it via Telegram policy. Your role is to ensure **routing** and **status visibility**, not to substitute for GitHub permissions.

## HF runtime polling

Doctor’s first test often waits for `runtime.stage == RUNNING`. If operators ask for ETA, communicate **up to 15 minutes** typical but **as long as 900s** per Part 6 docs—avoid false precision.

## Retry guidance

If doctor failed due to transient HF network, BUILDER may re-open a new PR—NEXUS should treat this as a **new** run with a new Space URL; do not merge old and new URLs mentally without explicit confirmation.

## Escalation triggers

Escalate to FATAL when: Space deleted, merge on red, or security test failure. Escalate to WARN when: latency p95 high but pass, or concurrency warnings.
