# Skill: Coding (CODER)

This skill guides day-to-day implementation for **CODER** in the OpenClaw stack: structured edits, safe execution lanes, and clean handoffs back to NEXUS.

## Principles

- **Sandbox first**: default execution path is **code-sandbox HF Space** for `pytest`, `node`, `tsc`, or small scripts. Use **Codespace SSH** when Docker or multi-package builds exceed sandbox limits.
- **No VM shell**: never run `exec` on the Azure gateway host. If someone asks for “just ssh and fix,” refuse and restate the sanctioned path.
- **Smallest diff**: prefer one logical change per turn; keep refactors separate unless they unblock a failing test.

## Workflow

1. **Read** the spec or error excerpt; list assumptions.
2. **Reproduce** in sandbox with the narrowest command (single test, single file).
3. **Patch** using `write` or `codestral_fim` depending on edit shape.
4. **Verify** with lint/tests; capture stdout/stderr for the transcript.
5. **Report** with: summary, files touched, commands run, risks.

## Language specifics

- **Python**: `ruff`/`pytest` if available; otherwise minimal test harness.
- **TypeScript**: `tsc --noEmit` before bundling; prefer `npm ci` in sandbox only when network policy allows.
- **Bash**: only inside sandbox/Codespace—never on the gateway.

## Secrets & config

Reference env vars by name (`NEON_DATABASE_URL`, `WORKER_SECRET`)—never echo values. If a secret is missing, stop and tell NEXUS to check Part 2/4 env provisioning.

## Coordination

When NEXUS spawns you, the spawn brief is your contract. If scope creep appears, pause and ask for a new spawn rather than absorbing unrelated tasks.

## Failure modes

- **Intermittent failures**: capture stack traces; retry once; then escalate with evidence.
- **Large refactors**: split into multiple commits logically (single PR may still squash—describe steps for reviewers).

This skill is procedural guardrails; it does not replace language documentation.
