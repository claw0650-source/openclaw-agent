# Provider Notes — Pre-Live Verification

This document records verification findings for the Cloudflare LLM Router before going live.

---

## Check 1 — Snowflake Model Names

**Status:** ⚠ NEEDS FIX

The router uses short model names like `llama3.3-70b` and `mistral-7b`. Snowflake Cortex REST API requires specific model identifiers.

### Correct Snowflake Cortex Model Names

| Router Name | Snowflake Cortex Name | Status |
|-------------|----------------------|--------|
| `mistral-7b` | `mistral-7b` | ✓ Correct |
| `llama3.3-70b` | `snowflake-llama-3.3-70b` | ✗ NEEDS FIX |
| `mistral-large2` | `mistral-large2` | ✓ Correct |
| `llama3.1-8b` | `llama3.1-8b` | ✓ Correct |

### Required Fix for providers.ts

**Current code (line ~48):**
```typescript
{
  name: "snowflake",
  baseUrl: `https://${env.SF_ACCOUNT}.snowflakecomputing.com/api/v2/cortex/v1`,
  getApiKey: async () => ({ key: env.SF_PAT, keyId: "sf_pat" }),
},
```

**Issue:** The model name transformation happens in `selector.ts` which returns `llama3.3-70b`, but Snowflake requires `snowflake-llama-3.3-70b`.

**Fix location:** `src/selector.ts` — add Snowflake-specific model name mapping.

**Suggested fix:**
```typescript
// In selector.ts, add Snowflake model name mapping
function toSnowflakeModel(model: string): string {
  const mapping: Record<string, string> = {
    "llama3.3-70b": "snowflake-llama-3.3-70b",
  };
  return mapping[model] || model;
}

// Then in the Snowflake provider call, transform the model name
```

---

## Check 2 — Fireworks Model Names

**Status:** ✗ NEEDS FIX

Fireworks AI requires the full resource path format: `accounts/fireworks/models/<model-name>`

### Current Code Analysis

**providers.ts line ~56:**
```typescript
{
  name: "fireworks",
  baseUrl: "https://api.fireworks.ai/inference/v1",
  // ...
},
```

**Does providers.ts prepend the prefix?** NO

The `baseUrl` is correct (`https://api.fireworks.ai/inference/v1`), but the model name sent in the request body needs the full path.

### Required Fix

**Fix location:** `src/index.ts` or `src/providers.ts` — where the request body is constructed.

**Suggested fix in providers.ts:**
```typescript
// Add pathTransform for Fireworks to prepend model prefix
{
  name: "fireworks",
  baseUrl: "https://api.fireworks.ai/inference/v1",
  pathOverride: "",  // Already correct
  // Add model prefix transformation
  modelPrefix: "accounts/fireworks/models/",
  getApiKey: async (_env, kv) => {
    // ... existing code
  },
},
```

**Then in index.ts where request is forwarded:**
```typescript
// Before sending to Fireworks
if (provider.name === "fireworks") {
  requestBody.model = `accounts/fireworks/models/${requestBody.model}`;
}
```

---

## Check 3 — DO Gradient AI Path

**Status:** ✓ CORRECT (but verify pathOverride behavior)

### Current Configuration

**providers.ts line ~73:**
```typescript
{
  name: "digitalocean",
  baseUrl: "https://api.digitalocean.com/v2/gen-ai/llms/chat/completions",
  getApiKey: async () => ({ key: env.DO_KEY, keyId: "do_key" }),
  pathOverride: "",
},
```

### Issue Identified

**The baseUrl is INCORRECT.** 

Per DigitalOcean Gradient AI documentation:
- **Correct base URL:** `https://inference.do-ai.run`
- **Endpoint path:** `/v1/chat/completions`
- **Full URL:** `https://inference.do-ai.run/v1/chat/completions`

**Current baseUrl in providers.ts:** `https://api.digitalocean.com/v2/gen-ai/llms/chat/completions`
- This is the OLD/INCORRECT URL (DO admin API, not inference endpoint)

### Required Fix

**Fix providers.ts:**
```typescript
{
  name: "digitalocean",
  baseUrl: "https://inference.do-ai.run",  // ← Changed
  getApiKey: async () => ({ key: env.DO_KEY, keyId: "do_key" }),
  pathOverride: "/v1/chat/completions",  // ← Changed from ""
},
```

**Explanation:**
- Option A (full URL): `https://inference.do-ai.run/v1/chat/completions` — used in cURL
- Option B (base + path): `base: https://inference.do-ai.run` + `path: /v1/chat/completions`

The router uses Option B pattern (baseUrl + pathOverride), so:
- `baseUrl` = `https://inference.do-ai.run`
- `pathOverride` = `/v1/chat/completions`

---

## Summary of Required Fixes

| Provider | Issue | Fix Required | Priority |
|----------|-------|--------------|----------|
| Snowflake | `llama3.3-70b` → `snowflake-llama-3.3-70b` | Add model name mapping in selector.ts | HIGH |
| Fireworks | Missing `accounts/fireworks/models/` prefix | Prepend prefix in request body | HIGH |
| DigitalOcean | Wrong baseUrl (admin API vs inference) | Change baseUrl + pathOverride | CRITICAL |

---

## Exact Lines to Change

### providers.ts — DigitalOcean (CRITICAL)

**Change lines ~73-78 from:**
```typescript
{
  name: "digitalocean",
  baseUrl: "https://api.digitalocean.com/v2/gen-ai/llms/chat/completions",
  getApiKey: async () => ({ key: env.DO_KEY, keyId: "do_key" }),
  pathOverride: "",
},
```

**To:**
```typescript
{
  name: "digitalocean",
  baseUrl: "https://inference.do-ai.run",
  getApiKey: async () => ({ key: env.DO_KEY, keyId: "do_key" }),
  pathOverride: "/v1/chat/completions",
},
```

### selector.ts — Snowflake Model Mapping (HIGH)

**Add after `selectModel` function:**
```typescript
/**
 * Transform model name for Snowflake Cortex compatibility.
 */
export function toSnowflakeModel(model: string): string {
  const mapping: Record<string, string> = {
    "llama3.3-70b": "snowflake-llama-3.3-70b",
  };
  return mapping[model] || model;
}
```

**Then in index.ts where Snowflake request is made:**
```typescript
if (provider.name === "snowflake") {
  requestBody.model = toSnowflakeModel(requestBody.model);
}
```

### index.ts — Fireworks Model Prefix (HIGH)

**In the request forwarding logic, before sending to Fireworks:**
```typescript
if (provider.name === "fireworks") {
  requestBody.model = `accounts/fireworks/models/${requestBody.model}`;
}
```

---

## Verification Steps After Fixes

1. **Snowflake:**
   ```bash
   curl -H "Authorization: Bearer $SF_PAT" \
     -d '{"model":"snowflake-llama-3.3-70b","messages":[{"role":"user","content":"hi"}]}' \
     "https://$SF_ACCOUNT.snowflakecomputing.com/api/v2/cortex/v1/chat/completions"
   ```

2. **Fireworks:**
   ```bash
   curl -H "Authorization: Bearer $FW_KEY_1" \
     -d '{"model":"accounts/fireworks/models/llama-v3p1-8b-instruct","messages":[{"role":"user","content":"hi"}]}' \
     "https://api.fireworks.ai/inference/v1/chat/completions"
   ```

3. **DigitalOcean:**
   ```bash
   curl -H "Authorization: Bearer $DO_KEY" \
     -d '{"model":"llama3.1-8b","messages":[{"role":"user","content":"hi"}]}' \
     "https://inference.do-ai.run/v1/chat/completions"
   ```

---

**Generated:** 2026-03-22
**Status:** Document ready — fixes need to be applied before router goes live
