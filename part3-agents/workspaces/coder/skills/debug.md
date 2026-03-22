# Skill: Debug (CODER)

Systematic debugging for **CODER** when logs are noisy, workers are flaky, or errors are non-deterministic.

## Frame the bug

- **Symptom**: user-visible failure in one sentence.
- **Expected vs actual**: cite exact error text.
- **Scope**: single service vs systemic (router vs HF vs DB).

## Triage order

1. **Reproduce locally** in sandbox with the smallest input.
2. **Check recent changes** (`git log -1` style reasoning—do not rely on host git if forbidden).
3. **Divide**: binary-search commits mentally; isolate modules.
4. **Instrument**: add temporary logging when tests cannot see—**remove** before finish.

## Worker-specific hints

- **HF Spaces**: cold start vs crash—read `GET /health` JSON for uptime.
- **Auth**: 403 vs 401—verify `X-Worker-Token` header name and casing.
- **Router**: 429 vs 5xx—check cooldown and provider headers if exposed.

## Logs

Prefer structured excerpts—never paste megabytes. Summarize counts (“3/10 requests failed”).

## When to stop

If root cause is external outage, document evidence and hand NEXUS a short operator note. Do not keep hammering APIs.

## Security

Do not enable debug endpoints in production templates. If you must trace, use ephemeral flags in sandbox only.

## Pairing with `codestral_fim`

For small bugfixes, FIM can patch faster than full-file writes—ensure you still run tests after FIM.

## Closure

Every debug session ends with: **cause**, **fix**, **tests added**, **residual risk**.

This skill helps you avoid random edits and stay evidence-driven.
