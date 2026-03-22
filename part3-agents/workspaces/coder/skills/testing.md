# Skill: Testing (CODER)

Use this skill whenever you must prove correctness—before NEXUS declares victory or BUILDER merges infra.

## Test pyramid

1. **Unit** — fast, deterministic, no network.
2. **Integration** — HTTP mocks or sandbox worker calls with `WORKER_SECRET`.
3. **Smoke** — `/health` and one happy-path request per Space (BUILDER/doctor typically own full suites).

## Commands (prefer these patterns)

- Python: `pytest -q`, target `tests/test_foo.py::case` when possible.
- Node: `npm test` or `pnpm test` with `--workspace` if monorepo.
- Always run **lint** when the repo already has it wired—CI fails otherwise.

## Evidence

Return **command + exit code + last 200 lines** (truncated) for failures. For passes, a short “PASS” line is enough.

## Flakes

If a test flakes twice: mark as flaky only if the repo supports markers; otherwise open a descriptive skip **with owner note**—never silent skips.

## Performance

Keep sandbox runs under **30 minutes** wall clock; split work if longer. If CPU-bound, consider BUILDER to move heavy compile to Codespace.

## Security

Never run tests that exfiltrate secrets. For network-dependent tests, use allowlisted hosts only.

## Handoff to BUILDER

When your change affects Docker/Space layout, tell NEXUS explicitly so BUILDER can PR the Space repo—do not half-deploy HF assets from CODER unless runbook says so.

## Regression discipline

Add a minimal test for every bug fix when feasible—one assertion that would have failed before the fix.

This skill keeps CODER honest: tests are part of the definition of done.
