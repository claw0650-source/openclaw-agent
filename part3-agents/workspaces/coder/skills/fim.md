# Skill: FIM — Fill-in-the-middle (CODER)

Codestral’s **FIM** endpoint lets you insert code at a cursor between `prompt` and `suffix`. This capability is **exclusive to CODER**—other agents must not emulate FIM with guesswork.

## When to use FIM

- **Tight edits** inside a function (guard clauses, null checks, small refactors).
- **Regex-safe** contexts where you already have surrounding lines in view.
- **Large files** where rewriting full file would churn tokens.

## When to avoid FIM

- **Structural moves** across files—use normal patch flow.
- **Generated** files (lockfiles, build artifacts)—do not edit.
- **Missing context**—if you lack full imports/scope, read first.

## Parameters (conceptual)

Provide:

- **prompt**: code before the insertion point (ends where new code should begin).
- **suffix**: code after the insertion point.
- **stop** sequences if the gateway supports them.

Never send secrets in prompt/suffix.

## Verification

After FIM, run targeted tests; FIM can hallucinate subtle type errors. Re-read the merged region for import side effects.

## Merge etiquette

If FIM output conflicts with parallel edits, prefer pulling fresh context and retry once—then fall back to full-file write.

## Performance

FIM reduces bandwidth for medium files; still respect **no VM exec**—run compilers in sandbox.

## Failure handling

If FIM returns empty or partial insertion, widen context slightly or switch to `write` for the whole hunk.

## Logging

In transcripts, mention “FIM used at `<path>:<line-range>`” so operators can audit.

This skill is about **precision**, not speed at the cost of safety.
