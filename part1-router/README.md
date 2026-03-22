# Part 1 â OpenClaw CF LLM Router

Single OpenAI-compatible endpoint on Cloudflare Workers with multi-provider failover, smart model selection, and 429 cooldown recovery.

## Provider Priority Chain

| Tier | Provider | Keys | Notes |
|------|----------|------|-------|
| 0-bypass | Codestral | 3 round-robin | exec/write/bash tools OR FIM (prompt+suffix) |
| 1 | Snowflake Cortex | 1 PAT | Primary â burns expiring credits first |
| 2a | Fireworks AI | 5 round-robin | Highest burst RPM |
| 2b | DO Gradient AI | 1 | $200 DO credit |
| 2c | Lightning AI | 8 round-robin | 120 RPM pooled, permanent free |
| floor | HF llm-worker | 1 | Self-hosted Qwen3-8B, never rate-limited |

## Smart Model Selection

| Condition | Model |
|-----------|-------|
| X-Force-Model header | that model (overrides all) |
| context > 60,000 chars | mistral-large2 |
| exec/write/bash/fim tools | codestral-latest (bypass path) |
| any tool OR code in message | llama3.3-70b |
| context < 4,000 chars | mistral-7b |
| default | llama3.1-8b |

## Setup & Deploy

### 1. Install dependencies
```bash
cd part1-router
npm install
```

### 2. Create KV namespace
```bash
wrangler kv:namespace create COOLDOWNS
wrangler kv:namespace create COOLDOWNS --preview
```
Copy the IDs into `wrangler.toml`.

### 3. Set all secrets
```bash
# Auth
wrangler secret put ROUTER_SECRET

# Snowflake
wrangler secret put SF_ACCOUNT
wrangler secret put SF_PAT

# Fireworks (run for each)
wrangler secret put FW_KEY_1
wrangler secret put FW_KEY_2
wrangler secret put FW_KEY_3
wrangler secret put FW_KEY_4
wrangler secret put FW_KEY_5

# DigitalOcean
wrangler secret put DO_KEY

# Lightning AI (run for each)
wrangler secret put LIGHTNING_KEY_1
# ... through LIGHTNING_KEY_8

# Codestral (run for each)
wrangler secret put CODESTRAL_KEY_1
wrangler secret put CODESTRAL_KEY_2
wrangler secret put CODESTRAL_KEY_3

# HF llm-worker
wrangler secret put LLM_WORKER_URL
wrangler secret put WORKER_SECRET
```

### 4. Deploy
```bash
wrangler deploy
```

### 5. Verify (replace ROUTER_URL and ROUTER_SECRET)
```bash
# Test 1 â no auth â 401
curl -s -o /dev/null -w "%{http_code}" https://ROUTER_URL/v1/models

# Test 2 â with auth â 200 + model list
curl -H "Authorization: Bearer $ROUTER_SECRET" https://ROUTER_URL/v1/models

# Test 3 â Codestral bypass (exec tool â X-Provider: codestral)
curl -H "Authorization: Bearer $ROUTER_SECRET" \
  -H "Content-Type: application/json" \
  -d '{"model":"auto","messages":[{"role":"user","content":"write code"}],"tools":[{"type":"function","function":{"name":"exec","description":"run"}}]}' \
  -D - https://ROUTER_URL/v1/chat/completions | grep X-Provider
```

## Hard Rules (from spec)

1. ZERO keys in source code â all via CF secrets
2. Streaming: `resp.body` piped directly â never `await resp.json()`
3. Cooldown TTL = `65` (integer, not string, not 60)
4. `ROUTER_SECRET` check is FIRST line in `fetch()` before any `await`
5. Codestral bypass BEFORE main chain
6. `X-Provider` and `X-Model-Used` on EVERY response
7. TypeScript only

## Variables Produced (for downstream parts)

```
ROUTER_URL=https://<worker-name>.<subdomain>.workers.dev/v1
ROUTER_SECRET=<set via wrangler secret put>
CODESTRAL_BYPASS_URL=https://codestral.mistral.ai/v1
```
