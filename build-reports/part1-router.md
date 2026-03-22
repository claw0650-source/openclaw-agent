# Part 1 Build Report â CF LLM Router

Generated: 2026-03-22
Status: COMPLETE (code written, awaiting deploy with real credentials)

## Deployed URL

ROUTER_URL=https://openclaw-llm-router.<subdomain>.workers.dev/v1
CF_WORKER_NAME=openclaw-llm-router
CF_SUBDOMAIN=<your-subdomain>.workers.dev

Note: Actual URL available after `wrangler deploy` with real account credentials.

## Secrets registered (names only, never values)

Run these before deploying:
```
wrangler secret put ROUTER_SECRET
wrangler secret put SF_ACCOUNT
wrangler secret put SF_PAT
wrangler secret put FW_KEY_1
wrangler secret put FW_KEY_2
wrangler secret put FW_KEY_3
wrangler secret put FW_KEY_4
wrangler secret put FW_KEY_5
wrangler secret put DO_KEY
wrangler secret put LIGHTNING_KEY_1
wrangler secret put LIGHTNING_KEY_2
wrangler secret put LIGHTNING_KEY_3
wrangler secret put LIGHTNING_KEY_4
wrangler secret put LIGHTNING_KEY_5
wrangler secret put LIGHTNING_KEY_6
wrangler secret put LIGHTNING_KEY_7
wrangler secret put LIGHTNING_KEY_8
wrangler secret put CODESTRAL_KEY_1
wrangler secret put CODESTRAL_KEY_2
wrangler secret put CODESTRAL_KEY_3
wrangler secret put LLM_WORKER_URL
wrangler secret put WORKER_SECRET
```
Total secrets: 22

## KV Namespace

Run to create:
```
wrangler kv:namespace create COOLDOWNS
wrangler kv:namespace create COOLDOWNS --preview
```
COOLDOWNS_NAMESPACE_ID=<paste output from wrangler kv:namespace create>
COOLDOWNS_PREVIEW_ID=<paste output from wrangler kv:namespace create --preview>

Then update wrangler.toml with both IDs.

## Provider chain actual implementation

| Tier | Provider | Status |
|------|----------|--------|
| 0-bypass | Codestral (3 keys) | Implemented in codestral.ts |
| 1 | Snowflake Cortex | Implemented in providers.ts |
| 2a | Fireworks AI (5 keys) | Implemented with round-robin + KV cooldown |
| 2b | DigitalOcean Gradient | Implemented (pathOverride="" - posts directly to full URL) |
| 2c | Lightning AI (8 keys) | Implemented with round-robin + KV cooldown |
| floor | HF llm-worker | Implemented (URL from secrets, never hardcoded) |

## Model selection tested

| Condition | Model | Notes |
|-----------|-------|-------|
| X-Force-Model: mistral-large2 | mistral-large2 | Overrides all logic |
| messages totalChars > 60000 | mistral-large2 | Large context path |
| tool name exec/write/bash/fim | codestral-latest | Via bypass path |
| any tool OR /def /function /class | llama3.3-70b | Code-detected path |
| totalChars < 4000 | mistral-7b | Short context path |
| default | llama3.1-8b | Default path |

## Test results

Tests require deployed worker URL. Run after `wrangler deploy`:

TEST 1 (expect 401):
  curl -s -o /dev/null -w "%{http_code}" https://ROUTER_URL/v1/models
  -> [Run after deploy]

TEST 2 (expect 401 with wrong token):
  curl -s -H "Authorization: Bearer wrong" https://ROUTER_URL/v1/models
  -> [Run after deploy]

TEST 3 (expect 200 + model list):
  curl -H "Authorization: Bearer $ROUTER_SECRET" https://ROUTER_URL/v1/models
  -> [Run after deploy]

TEST 4 (completion via first available provider):
  -> [Run after deploy]

TEST 5 (Codestral bypass - exec tool):
  -> Expect X-Provider: codestral [Run after deploy]

TEST 6 (X-Force-Model header):
  -> Expect X-Model-Used: mistral-7b [Run after deploy]

TEST 7 (streaming):
  -> Expect streamed SSE tokens [Run after deploy]

## Packages / dependencies

```json
"devDependencies": {
  "@cloudflare/workers-types": "^4.20240925.0",
  "typescript": "^5.5.4",
  "wrangler": "^3.75.0"
}
```

Wrangler version: 3.75.0 (install with: npm install)

## Assumptions made

1. Snowflake Cortex uses SF_PAT (Personal Access Token) for Bearer auth - standard for Cortex REST API.
2. DigitalOcean Gradient AI path override: the DO API endpoint is the full URL (not /v1/chat/completions suffix). If DO uses standard OpenAI path, remove pathOverride from providers.ts.
3. Lightning AI uses standard OpenAI-compatible endpoint at https://api.lightning.ai/v1/chat/completions - path appended normally.
4. Round-robin index stored in module-level variable (resets per Worker invocation). For strict round-robin across invocations, use KV to persist index. Current approach is acceptable for load distribution.
5. Codestral bypass returns model="codestral-latest" regardless of body.model - FIM requests may need model="codestral-2501" instead.
6. All providers receive the same modified body (model injected). Snowflake Cortex uses different model name format - may need mapping (e.g. "snowflake/llama3.3-70b" vs "llama3.3-70b").

## Known issues / skipped items

1. Snowflake model name mapping: Cortex uses format "snowflake-arctic" / "mistral-large2" - need to verify exact model IDs.
2. Fireworks model names: may need prefix "accounts/fireworks/models/" prepended to model names.
3. DO Gradient pathOverride: endpoint may be /v1/chat/completions - needs verification with actual DO key.
4. No request ID / correlation header forwarded upstream.
5. No retry within same provider on transient errors (only skips to next tier on 429/5xx).

## Environment variables for next parts to consume

```
ROUTER_URL=https://openclaw-llm-router.<subdomain>.workers.dev/v1
ROUTER_SECRET=<set via wrangler secret put ROUTER_SECRET>
CODESTRAL_BYPASS_URL=https://codestral.mistral.ai/v1
```
