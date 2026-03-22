# Skill: Research (RESEARCHER)

Structured research for **RESEARCHER** using **HF workers only**—never local Playwright or ad hoc curl from the gateway unless the tool maps to an approved worker.

## Plan

1. **Restate** the question in one sentence.
2. **List sources** you will consult (docs, papers, repos).
3. **Choose worker**:
   - Public web pages → `browser_hf` (scrape/fetch endpoints per Space contract).
   - PDFs → `pdf_hf` with URL or uploaded path policy.
   - Semantic similarity → `embed_hf` for clustering quotes.
4. **Execute** minimal calls—prefer one deep pass over many shallow ones.

## Evidence rules

- Every non-trivial claim gets a citation: URL + accessed date if dynamic.
- Quote length: keep under ~40 words per quote unless broader context needed.
- Primary sources beat blogs; official specs beat StackOverflow when both exist.

## Uncertainty

Use explicit labels: **sourced**, **inferred**, **unknown**. If workers disagree, present both results and explain likely reasons (version skew, paywall, etc.).

## Rate & retries

Cold workers may 502—retry once with backoff. If still failing, report partial results and the error string—do not fabricate content.

## Scope control

Refuse credential probing, illegal content, or bypassing paywalls. If research touches security-sensitive areas, stop at description and recommend a human operator.

## Output

Finish with **Answer**, **Sources**, **Gaps**—BUILDER and CODER rely on this structure.

## Privacy

Strip emails, tokens, and personal data from quotes.

This skill keeps RESEARCHER honest and worker-aligned.
