/**
 * OpenClaw CF LLM Router ÃÃÂ¢ Main Worker Entry
 *
 * Provider priority (hard order):
 *   0-bypass: Codestral  ÃÃÂ¢ exec/write/bash tools OR FIM (prompt+suffix)
 *   1: Snowflake Cortex  ÃÃÂ¢ https://{SF_ACCOUNT}.snowflakecomputing.com/api/v2/cortex/v1
 *   2: Fireworks         ÃÃÂ¢ https://api.fireworks.ai/inference/v1  (5 keys round-robin)
 *   3: DO Gradient       ÃÃÂ¢ https://api.digitalocean.com/v2/gen-ai/llms/chat/completions
 *   4: Lightning AI      ÃÃÂ¢ https://api.lightning.ai  (8 keys round-robin)
 *   5: HF llm-worker     ÃÃÂ¢ {LLM_WORKER_URL}/v1
 *
 * Hard rules:
 *   - ROUTER_SECRET check is first, before any await
 *   - Streaming: pipe resp.body directly, never await resp.json()
 *   - Cooldown TTL = 65 (integer)
 *   - X-Provider + X-Model-Used on every response
 */

import { validateAuth } from "./auth";
import { shouldBypassToCodestral, handleCodestral } from "./codestral";
import { getProviders } from "./providers";
import { selectModel } from "./selector";
import { setCooldown, isCoolingDown } from "./cooldown";
import type { Env } from "./providers";

export default {
  async fetch(request: Request, env: Env, _ctx: ExecutionContext): Promise<Response> {
    // ÃÃÂ­ÃÃÂ­ÃÃÂ­ STEP 1: Auth check ÃÃÂ¢ FIRST before any await ÃÃÂ­ÃÃÂ­ÃÃÂ­
    const authError = validateAuth(request, env.ROUTER_SECRET);
    if (authError) return authError;

    const url = new URL(request.url);
    const path = url.pathname;

    // Handle /v1/models ÃÃÂ¢ return static model list
    if (request.method === "GET" && path === "/v1/models") {
      return new Response(
        JSON.stringify({
          object: "list",
          data: [
            { id: "auto", object: "model", owned_by: "openclaw" },
            { id: "mistral-7b", object: "model", owned_by: "snowflake" },
            { id: "llama3.1-8b", object: "model", owned_by: "snowflake" },
            { id: "llama3.3-70b", object: "model", owned_by: "fireworks" },
            { id: "mistral-large2", object: "model", owned_by: "snowflake" },
            { id: "codestral-latest", object: "model", owned_by: "codestral" },
          ],
        }),
        {
          status: 200,
          headers: {
            "Content-Type": "application/json",
            "X-Provider": "router",
            "X-Model-Used": "none",
          },
        }
      );
    }

    // Only proxy POST requests for chat completions / completions
    if (request.method !== "POST") {
      return new Response(JSON.stringify({ error: "Method not allowed" }), {
        status: 405,
        headers: {
          "Content-Type": "application/json",
          "X-Provider": "router",
          "X-Model-Used": "none",
        },
      });
    }

    // Parse request body
    let body: Record<string, unknown>;
    try {
      body = await request.json();
    } catch {
      return new Response(JSON.stringify({ error: "Invalid JSON body" }), {
        status: 400,
        headers: {
          "Content-Type": "application/json",
          "X-Provider": "router",
          "X-Model-Used": "none",
        },
      });
    }

    // ÃÃÂ­ÃÃÂ­ÃÃÂ­ STEP 2: Codestral bypass (Tier 0) ÃÃÂ¢ before main chain ÃÃÂ­ÃÃÂ­ÃÃÂ­
    if (shouldBypassToCodestral(body)) {
      return handleCodestral(request, path, body, env);
    }

    // ÃÃÂ­ÃÃÂ­ÃÃÂ­ STEP 3: Smart model selection ÃÃÂ­ÃÃÂ­ÃÃÂ­
    const forceModel = request.headers.get("X-Force-Model");
    const selectedModel = selectModel({
      messages: body.messages as Array<{ role: string; content: string }>,
      tools: body.tools as Array<{ type: string; function?: { name: string } }>,
      prompt: body.prompt as string | undefined,
      forceModel,
    });
    body.model = selectedModel;

    // ÃÃÂ­ÃÃÂ­ÃÃÂ­ STEP 4: Walk provider chain in priority order ÃÃÂ­ÃÃÂ­ÃÃÂ­
    const providers = getProviders(env);

    for (const provider of providers) {
      const keyInfo = await provider.getApiKey(env, env.COOLDOWNS);
      if (!keyInfo) {
        // All keys for this provider are cooling down ÃÃÂ¢ skip to next
        continue;
      }

      // Build upstream URL
      let upstreamUrl: string;
      if (provider.pathOverride !== undefined) {
        // DigitalOcean: baseUrl IS the full endpoint
        upstreamUrl = provider.baseUrl;
      } else {
        upstreamUrl = `${provider.baseUrl}${path}`;
      }

      // Build headers
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
        Authorization: `Bearer ${keyInfo.key}`,
      };

      const upstreamReq = new Request(upstreamUrl, {
        method: "POST",
        headers,
        body: JSON.stringify(body),
      });

      let resp: Response;
      try {
        resp = await fetch(upstreamReq);
      } catch {
        // Network error ÃÃÂ¢ try next provider
        continue;
      }

      if (resp.status === 429) {
        await setCooldown(env.COOLDOWNS, keyInfo.keyId);
        continue; // try next provider
      }

      if (resp.status >= 500) {
        // Server error ÃÃÂ¢ try next provider
        continue;
      }

      // Success ÃÃÂ¢ pipe response body directly (streaming support)
      return new Response(resp.body, {
        status: resp.status,
        headers: {
          "Content-Type": resp.headers.get("Content-Type") ?? "application/json",
          "X-Provider": provider.name,
          "X-Model-Used": selectedModel,
        },
      });
    }

    // All providers exhausted
    return new Response(
      JSON.stringify({ error: "All providers unavailable or rate-limited" }),
      {
        status: 503,
        headers: {
          "Content-Type": "application/json",
          "X-Provider": "none",
          "X-Model-Used": selectedModel,
          "Retry-After": "65",
        },
      }
    );
  },
};
