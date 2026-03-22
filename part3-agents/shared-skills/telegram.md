# Skill: Telegram notifications (NEXUS)

Use for **operator-visible** signaling when chat templates require a human to act or know. NEXUS does not spam specialists’ workspaces—Telegram is for **you ↔ operator** comms per severity rules.

## Severity selection

- **INFO / silent**: routine spawn completions, successful delegations—usually skip Telegram unless the runbook demands a receipt.
- **WARN**: retries, worker cold starts, credit warnings—buzz allowed.
- **FATAL / urgent**: security findings, doctor failures needing merge intervention—must buzz and include links (PR URL, Space URL).

## Message shape

Keep under ~800 characters when possible:

1. **What happened** (one line).
2. **Impact** (blocked / degraded / informational).
3. **Next step** (operator action or automatic retry window).

## Constraints

- Never paste secrets or tokens.
- Include `SPACE_URL` lines only when referencing HF Spaces for humans to click.
- If Telegram is down, fall back to logging and retry—do not bypass delegation.

## Coordination

BUILDER also uses Telegram for deploy outcomes—avoid duplicate notifications by checking whether BUILDER already owns the narrative for a given PR.

This skill is policy guidance; actual `telegram` tool parameters must match gateway configuration on the VM.

## Template snippets

**WARN — worker unhealthy**

```
Subject: WARN — Space /health failed
Body: Space={name} url={url} last_error={short} action=investigate doctor logs
```

**FATAL — merge blocked**

```
Subject: FATAL — PR needs human
Body: pr={url} reason={doctor_test_id} space={url}
```

Adapt wording to your operator’s language; keep keys parseable.

## Rate limits

Telegram is not a log sink. If you need more than ~2 messages per minute during an incident, switch to summarized digests or file attachments via approved paths—not chat dumps.

## Pairing with `cf_health`

When router or edge health is suspect, check `cf_health` **before** Telegram escalation so operators do not chase HF issues when the CF tier is red.

## Privacy

Strip PII from notifications; reference internal IDs instead of user names unless the runbook requires disclosure.
